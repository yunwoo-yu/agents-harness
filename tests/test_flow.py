"""실행 흐름 테스트: 보고 → 평가 → 게이트 → 커밋/머지, 그리고 거부 경로."""

from pathlib import Path
import json
import sys
import unittest

import support as s
from support import lib


class SameTreeTest(unittest.TestCase):
    def setUp(self):
        self.root = s.new_repo()
        (self.root / "c.txt").write_text("hi\n", encoding="utf-8")

    def commits(self) -> list[str]:
        return s.git(self.root, "log", "--format=%s").stdout.split("\n")[:-1]

    def test_report_check_finish_commits_reported_files(self):
        folder = s.report(self.root, "fix")
        self.assertEqual(s.check(self.root).returncode, 0)
        result = s.finish(self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.commits()[0], "테스트 커밋")
        self.assertTrue((folder / "done").exists())
        gates = json.loads((folder / "gates.json").read_text(encoding="utf-8"))
        self.assertEqual(gates["gates"][-1]["decision"], "committed")
        self.assertEqual(gates["gates"][-1]["eval_tree_hash"], gates["gates"][-1]["current_tree_hash"])
        self.assertEqual(gates["gates"][-1]["commit"], s.git(self.root, "rev-parse", "HEAD").stdout.strip())

    def test_finish_refuses_when_tree_moved_after_evaluation(self):
        folder = s.report(self.root, "fix")
        self.assertEqual(s.check(self.root).returncode, 0)
        (self.root / "c.txt").write_text("hi\n승인에 없던 줄\n", encoding="utf-8")
        result = s.finish(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("평가 시점 트리와 지금 트리가 다르다", result.stdout)
        self.assertIn("변경: c.txt", result.stdout)
        self.assertNotIn("테스트 커밋", self.commits()[0])
        self.assertFalse((folder / "done").exists())

    def test_force_does_not_override_tree_drift(self):
        s.report(self.root, "fix")
        self.assertEqual(s.check(self.root).returncode, 0)
        (self.root / "secret.txt").write_text("몰래 추가\n", encoding="utf-8")
        (self.root / "base.txt").write_text("몰래 고침\n", encoding="utf-8")
        result = s.finish(self.root, "--force")
        self.assertEqual(result.returncode, 1)
        self.assertIn("거부", result.stdout)
        self.assertEqual(self.commits()[-1], "init")

    def test_new_untracked_file_only_is_allowed(self):
        folder = s.report(self.root, "fix")
        self.assertEqual(s.check(self.root).returncode, 0)
        (self.root / "test-artifact.log").write_text("산출물\n", encoding="utf-8")
        result = s.finish(self.root)
        self.assertEqual(result.returncode, 0, result.stdout)
        tracked = s.git(self.root, "show", "--name-only", "--format=", "HEAD").stdout.split()
        self.assertEqual(tracked, ["c.txt"])
        gates = json.loads((folder / "gates.json").read_text(encoding="utf-8"))
        self.assertEqual(gates["gates"][-1]["decision"], "committed")

    def test_finish_refuses_rejected_verdict_without_force(self):
        folder = s.report(self.root, "fix")
        self.assertEqual(s.check(self.root, env={"AG_STUB_VERDICT": "불합격"}).returncode, 0)
        result = s.finish(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("판정이 합격이 아니다: 불합격", result.stdout)
        self.assertEqual(self.commits()[-1], "init")
        forced = s.finish(self.root, "--force")
        self.assertEqual(forced.returncode, 0, forced.stdout)
        record = json.loads((folder / "gates.json").read_text(encoding="utf-8"))["gates"][-1]
        self.assertTrue(record["forced"])
        self.assertEqual(record["decision"], "committed")

    def test_finish_refuses_tree_warning_without_force(self):
        folder = s.report(self.root, "fix")
        self.assertEqual(s.check(self.root, env={"AG_STUB_TOUCH": str(self.root / "base.txt")}).returncode, 0)
        # 평가자가 고친 파일을 감독관이 되돌려도, 평가 기록의 경고는 남는다.
        s.git(self.root, "checkout", "--", "base.txt")
        result = s.finish(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("트리 경고", result.stdout)
        self.assertEqual(self.commits()[-1], "init")
        forced = s.finish(self.root, "--force")
        self.assertEqual(forced.returncode, 0, forced.stdout)

    def test_finish_refuses_stale_evaluation(self):
        folder = s.report(self.root, "fix")
        self.assertEqual(s.check(self.root).returncode, 0)
        (folder / "brief.md").write_text("## 작업 지시서\n- 작업 이름: fix\n- 목표: 바뀐 지시서\n", encoding="utf-8")
        result = s.finish(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("마무리할 작업이 없다", result.stdout)

    def test_check_refuses_brief_with_other_name(self):
        folder = s.report(self.root, "fix")
        (folder / "brief.md").write_text("## 작업 지시서\n- 작업 이름: other\n", encoding="utf-8")
        result = s.check(self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("작업 이름이 다르다", result.stdout + result.stderr)

    def test_check_warns_when_evaluator_is_the_workers_tool(self):
        folder, _ = lib.record_info("fix", False, self.root, "claude")
        (folder / "brief.md").write_text(s.BRIEF.format(name="fix"), encoding="utf-8")
        (folder / "report.md").write_text(s.REPORT.format(info="## 작업 정보"), encoding="utf-8")
        result = s.run_ag(self.root, "check", "claude")
        self.assertIn("같은 도구 평가", result.stdout)


class VerifiedPromptTest(unittest.TestCase):
    def test_long_brief_goes_through_stdin(self):
        root = s.new_repo("long")
        (root / "c.txt").write_text("hi\n", encoding="utf-8")
        folder = s.report(root, "fix")
        record = s.BASE / "prompt-long.txt"
        big = f"## 작업 지시서\n- 작업 이름: fix\n\n" + "가" * 200_000
        (folder / "brief.md").write_text(big, encoding="utf-8")
        result = s.run_ag(root, "check", "claude", env={"AG_STUB_RECORD": str(record)})
        self.assertEqual(result.returncode, 0, result.stdout[-2000:] + result.stderr[-2000:])
        self.assertNotIn("Argument list too long", result.stderr)
        line = record.read_text(encoding="utf-8").strip().splitlines()[0]
        self.assertGreater(int(line.split()[1]), 150_000)

    def test_codex_evaluator_writes_output_file(self):
        root = s.new_repo("codex")
        (root / "c.txt").write_text("hi\n", encoding="utf-8")
        folder = s.report(root, "fix")
        result = s.run_ag(root, "check", "codex")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        evaluation = (folder / "evaluation.md").read_text(encoding="utf-8")
        self.assertIn("## 판정\n합격", evaluation)
        self.assertEqual(json.loads((folder / "evaluation.json").read_text(encoding="utf-8"))["verdict"], "합격")


class IsolatedTest(unittest.TestCase):
    def setUp(self):
        self.root = s.new_repo("iso")
        self.work = self.root.parent / "iso-work"
        s.git(self.root, "worktree", "add", "-q", "-b", "agent/fix", str(self.work))

    def test_isolated_report_check_squash_merge_and_cleanup(self):
        (self.work / "c.txt").write_text("hi\n", encoding="utf-8")
        s.commit(self.work)
        folder = s.report(self.work, "fix", isolated=True)
        self.assertTrue(json.loads((folder / "info.json").read_text(encoding="utf-8"))["commit"])
        self.assertEqual(s.check(self.root).returncode, 0)
        result = s.finish(self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(s.git(self.root, "show", "HEAD:c.txt").stdout, "hi\n")
        log = s.git(self.root, "log", "--format=%s").stdout.split()
        self.assertEqual(log, ["테스트", "커밋", "init"])  # squash로 작업 커밋 1개만 남는다
        self.assertFalse(self.work.exists())
        self.assertFalse(Path(f"{self.work}-eval").exists())
        self.assertNotIn("agent/fix", s.git(self.root, "branch", "--list").stdout)
        self.assertEqual(s.git(self.root, "status", "--short").stdout, "")

    def test_isolated_report_refuses_uncommitted_changes(self):
        (self.work / "c.txt").write_text("hi\n", encoding="utf-8")
        result = s.run_ag(self.work, "report", "fix", "--isolated")
        self.assertEqual(result.returncode, 1)
        self.assertIn("커밋 안 된 변경", result.stderr)

    def test_finish_refuses_when_worktree_head_moved(self):
        (self.work / "c.txt").write_text("hi\n", encoding="utf-8")
        s.commit(self.work)
        s.report(self.work, "fix", isolated=True)
        self.assertEqual(s.check(self.root).returncode, 0)
        (self.work / "c.txt").write_text("hi\n바뀜\n", encoding="utf-8")
        s.commit(self.work, "2차")
        result = s.finish(self.root, "--force")
        self.assertEqual(result.returncode, 1)
        self.assertIn("거부", result.stdout)


class VerifyTest(unittest.TestCase):
    def test_verify_passes_then_fails_after_drift(self):
        root = s.new_repo("verify")
        (root / "c.txt").write_text("hi\n", encoding="utf-8")
        s.report(root, "fix")
        self.assertEqual(s.run_ag(root, "verify").returncode, 1, "평가 전에는 통과하지 않는다")
        self.assertEqual(s.check(root).returncode, 0)
        ok = s.run_ag(root, "verify")
        self.assertEqual(ok.returncode, 0, ok.stdout)
        self.assertIn("통과", ok.stdout)
        (root / "c.txt").write_text("hi\n또 바뀜\n", encoding="utf-8")
        bad = s.run_ag(root, "verify")
        self.assertEqual(bad.returncode, 1)
        self.assertIn("거부", bad.stdout)

    def test_verify_records_gate_history(self):
        root = s.new_repo("history")
        (root / "c.txt").write_text("hi\n", encoding="utf-8")
        folder = s.report(root, "fix")
        self.assertEqual(s.check(root).returncode, 0)
        s.run_ag(root, "verify")
        gates = json.loads((folder / "gates.json").read_text(encoding="utf-8"))["gates"]
        self.assertEqual(gates[-1]["decision"], "verify")

    def test_verify_if_pending_works_as_a_git_hook(self):
        root = s.new_repo("hook")
        self.assertEqual(s.run_ag(root, "verify", "--if-pending").returncode, 0, "게이트할 작업이 없으면 통과")
        (root / "c.txt").write_text("hi\n", encoding="utf-8")
        s.report(root, "fix")
        pending = s.run_ag(root, "verify", "--if-pending")
        self.assertEqual(pending.returncode, 1, "보고만 하고 평가하지 않았으면 막는다")
        self.assertIn("평가 전 작업이 있다", pending.stdout)


class StatusTest(unittest.TestCase):
    def test_repositories_do_not_overwrite_each_other(self):
        first = s.new_repo("alpha")
        second = s.new_repo("alpha")
        (first / "c.txt").write_text("hi\n", encoding="utf-8")
        (second / "c.txt").write_text("hi\n", encoding="utf-8")
        first_folder = s.report(first, "fix")
        second_folder = s.report(second, "fix")
        self.assertNotEqual(first_folder, second_folder)
        first_status = s.run_ag(first).stdout
        second_status = s.run_ag(second).stdout
        self.assertIn(str(first_folder), first_status)
        self.assertNotIn(str(second_folder), first_status)
        self.assertIn("fix", first_status)
        self.assertIn("fix", second_status)

    def test_path_command_prints_run_folder(self):
        root = s.new_repo("path")
        result = s.run_ag(root, "path", "fix")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), str(lib.run_dir("fix", root)))

    def test_status_outside_repository(self):
        plain = s.BASE / "plain"
        plain.mkdir(exist_ok=True)
        result = s.run_ag(plain)
        self.assertEqual(result.returncode, 1)
        self.assertIn("git 저장소가 아니다", result.stdout)


class HookTest(unittest.TestCase):
    def test_pre_commit_gate_lets_the_approved_commit_through(self):
        root = s.new_repo("hook")
        hook = root / ".git" / "hooks" / "pre-commit"
        hook.write_text(f"#!/bin/sh\nexec {sys.executable} {s.BIN / 'ag'} verify --if-pending\n", encoding="utf-8")
        hook.chmod(0o755)
        (root / "c.txt").write_text("hi\n", encoding="utf-8")
        s.report(root, "fix")
        self.assertEqual(s.check(root).returncode, 0)
        result = s.finish(root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(s.git(root, "show", "--format=%s", "--name-only", "HEAD").stdout.split()[:2], ["테스트", "커밋"])


class ClauseTest(unittest.TestCase):
    def test_finish_without_evaluation_is_refused(self):
        root = s.new_repo("nothing")
        result = s.finish(root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("마무리할 작업이 없다", result.stdout)


if __name__ == "__main__":
    unittest.main()
