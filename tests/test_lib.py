"""순수 로직 테스트: 트리 해시, --since 분류, 판정·파일 목록 파싱, 역할 파일 규칙, 저장소 분리."""

from pathlib import Path
import os
import tempfile
import unittest

import support as s
from support import lib


class TreeHashTest(unittest.TestCase):
    def test_same_tree_same_hash(self):
        root = s.new_repo()
        first, _ = lib.snapshot(root)
        second, _ = lib.snapshot(root)
        self.assertEqual(first, second)

    def test_content_change_changes_hash(self):
        root = s.new_repo()
        before, _ = lib.snapshot(root)
        (root / "base.txt").write_text("base\n한 줄 더\n", encoding="utf-8")
        after, data = lib.snapshot(root)
        self.assertNotEqual(before, after)
        code, lines = lib.changes(before, data)
        self.assertEqual(code, 2)
        self.assertIn("변경: base.txt", lines)

    def test_executable_bit_changes_hash(self):
        root = s.new_repo()
        before, _ = lib.snapshot(root)
        (root / "base.txt").chmod(0o755)
        after, data = lib.snapshot(root)
        self.assertNotEqual(before, after)
        self.assertEqual(lib.changes(before, data)[0], 2)

    def test_untracked_file_is_code_one(self):
        root = s.new_repo()
        before, _ = lib.snapshot(root)
        (root / "note.txt").write_text("메모\n", encoding="utf-8")
        after, data = lib.snapshot(root)
        self.assertNotEqual(before, after)
        code, lines = lib.changes(before, data)
        self.assertEqual(code, 1)
        self.assertIn("새 미추적 파일: note.txt", lines)

    def test_ignored_file_does_not_change_hash(self):
        root = s.new_repo()
        (root / ".gitignore").write_text("out/\n", encoding="utf-8")
        s.commit(root, "ignore")
        before, _ = lib.snapshot(root)
        (root / "out").mkdir()
        (root / "out" / "build.log").write_text("빌드\n", encoding="utf-8")
        after, _ = lib.snapshot(root)
        self.assertEqual(before, after)

    def test_symlink_target_changes_hash(self):
        root = s.new_repo()
        os.symlink("base.txt", root / "link.txt")
        before, _ = lib.snapshot(root)
        (root / "other.txt").write_text("다른 파일\n", encoding="utf-8")
        (root / "link.txt").unlink()
        os.symlink("other.txt", root / "link.txt")
        after, _ = lib.snapshot(root)
        self.assertNotEqual(before, after)

    def test_new_commit_is_head_change(self):
        root = s.new_repo()
        before, _ = lib.snapshot(root)
        (root / "base.txt").write_text("커밋\n", encoding="utf-8")
        s.commit(root)
        after, data = lib.snapshot(root)
        code, lines = lib.changes(before, data)
        self.assertEqual(code, 2)
        self.assertTrue(any(line.startswith("HEAD 변경:") for line in lines))

    def test_staging_does_not_change_hash(self):
        root = s.new_repo()
        (root / "base.txt").write_text("base\n수정\n", encoding="utf-8")
        before, _ = lib.snapshot(root)
        s.git(root, "add", "base.txt")
        after, data = lib.snapshot(root)
        self.assertEqual(before, after, "stage 여부는 같은 상태다")
        self.assertEqual(lib.changes(before, data)[0], 0)

    def test_staging_a_new_file_does_not_change_hash(self):
        root = s.new_repo()
        (root / "note.txt").write_text("메모\n", encoding="utf-8")
        before, _ = lib.snapshot(root)
        s.git(root, "add", "note.txt")
        after, data = lib.snapshot(root)
        self.assertEqual(before, after)
        self.assertEqual(lib.changes(before, data)[0], 0)

    def test_bad_hash_is_error(self):
        root = s.new_repo()
        _, data = lib.snapshot(root)
        with self.assertRaises(lib.AgError):
            lib.changes("not-a-hash", data)
        with self.assertRaises(lib.AgError):
            lib.changes("0" * 40, data)

    def test_deleted_tracked_file_changes_hash(self):
        root = s.new_repo()
        before, _ = lib.snapshot(root)
        (root / "base.txt").unlink()
        after, data = lib.snapshot(root)
        self.assertNotEqual(before, after)
        self.assertEqual(lib.changes(before, data)[0], 2)


class VerdictTest(unittest.TestCase):
    def test_reads_verdict_word_with_reason(self):
        self.assertEqual(lib.parse_verdict("## 판정\n합격 — 조건을 모두 확인했다"), "합격")
        self.assertEqual(lib.parse_verdict("## 판정\n불합격: 테스트가 실패한다"), "불합격")
        self.assertEqual(lib.parse_verdict("## 판정\n**보류**"), "보류")
        self.assertEqual(lib.parse_verdict("## 판정\n`합격` — ok"), "합격")

    def test_rejects_template_line(self):
        self.assertIsNone(lib.parse_verdict("## 판정\n합격 | 불합격 | 보류 — 이유"))

    def test_rejects_word_with_suffix(self):
        self.assertIsNone(lib.parse_verdict("## 판정\n합격인 듯"))
        self.assertIsNone(lib.parse_verdict("## 판정\n보류중"))

    def test_rejects_missing_section(self):
        self.assertIsNone(lib.parse_verdict("# 평가\n합격"))
        self.assertIsNone(lib.parse_verdict("## 판정\n"))


class FileListTest(unittest.TestCase):
    def test_reads_bullets_and_strips_annotations(self):
        report = "## 변경 파일\n- src/a.ts\n* `src/b.ts`\n+ src/c.ts (신규)\n"
        self.assertEqual(lib.file_list(report), ["src/a.ts", "src/b.ts", "src/c.ts"])

    def test_empty_list(self):
        self.assertEqual(lib.file_list("## 변경 파일\n- 없음\n"), [])
        self.assertEqual(lib.file_list("## 결과\n완료\n"), [])

    def test_deduplicates(self):
        self.assertEqual(lib.file_list("## 변경 파일\n- a.txt\n- a.txt\n"), ["a.txt"])

    def test_rejects_paths_outside_repository(self):
        with self.assertRaises(lib.AgError):
            lib.file_list("## 변경 파일\n- ../outside.txt\n")
        with self.assertRaises(lib.AgError):
            lib.file_list("## 변경 파일\n- /etc/passwd\n")


class RoleTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=s.BASE, prefix="roles-"))
        self.saved = lib.AGENTS
        lib.AGENTS = self.tmp

    def tearDown(self):
        lib.AGENTS = self.saved

    def write(self, text, name="probe"):
        (self.tmp / f"{name}.md").write_text(text, encoding="utf-8")

    def role(self, **overrides):
        lines = {
            "name": "probe",
            "description": "테스트 역할",
            "disallowedTools": "Agent, Edit, Write",
            "codex-model": "gpt-test",
            "codex-sandbox": "read-only",
        }
        lines.update(overrides)
        body = "\n".join(f"{key}: {value}" for key, value in lines.items() if value is not None)
        return f"---\n{body}\n---\n\n본문\n"

    def test_accepts_valid_role(self):
        self.write(self.role())
        role = lib.load_role("probe")
        self.assertEqual(role.codex_model, "gpt-test")
        self.assertEqual(role.body, "본문")

    def test_rejects_name_mismatch(self):
        self.write(self.role(name="other"))
        with self.assertRaisesRegex(lib.AgError, "name"):
            lib.load_role("probe")

    def test_rejects_missing_description(self):
        self.write(self.role(description=None))
        with self.assertRaisesRegex(lib.AgError, "description"):
            lib.load_role("probe")

    def test_rejects_missing_agent_in_disallowed_tools(self):
        self.write(self.role(disallowedTools="Edit, Write"))
        with self.assertRaisesRegex(lib.AgError, "Agent"):
            lib.load_role("probe")

    def test_rejects_tools_allowlist(self):
        self.write(self.role(tools="Read, Edit"))
        with self.assertRaisesRegex(lib.AgError, "tools"):
            lib.load_role("probe")

    def test_rejects_dangerous_sandbox(self):
        self.write(self.role(**{"codex-sandbox": "danger-full-access"}))
        with self.assertRaisesRegex(lib.AgError, "codex-sandbox"):
            lib.load_role("probe")

    def test_rejects_missing_codex_model(self):
        self.write(self.role(**{"codex-model": None}))
        with self.assertRaisesRegex(lib.AgError, "codex-model"):
            lib.load_role("probe")

    def test_rejects_missing_frontmatter(self):
        self.write("# 그냥 마크다운\n")
        with self.assertRaisesRegex(lib.AgError, "frontmatter"):
            lib.load_role("probe")

    def test_rejects_unknown_role(self):
        with self.assertRaisesRegex(lib.AgError, "역할 파일이 없다"):
            lib.load_role("missing")

    def test_shipped_roles_are_valid(self):
        lib.AGENTS = self.saved
        for name in ("supervisor", "implementer", "evaluator"):
            self.assertEqual(lib.load_role(name).name, name)


class StateTest(unittest.TestCase):
    def test_same_name_in_two_repositories_is_separated(self):
        first = s.new_repo("alpha")
        second = s.new_repo("alpha")
        self.assertNotEqual(lib.run_dir("fix", first), lib.run_dir("fix", second))
        self.assertEqual(lib.run_dir("fix", first).name, "fix")

    def test_worktree_shares_repository_folder(self):
        root = s.new_repo("wt")
        work = root.parent / "wt-work"
        s.git(root, "worktree", "add", "-q", "-b", "agent/fix", str(work))
        self.assertEqual(s.folder_of(root, "fix"), s.folder_of(work, "fix"))

    def test_rejects_unsafe_name(self):
        root = s.new_repo()
        for name in ("../escape", "a/b", "", "x y"):
            with self.assertRaises(lib.AgError):
                lib.run_dir(name, root)

    def test_state_files_are_private(self):
        root = s.new_repo()
        folder, _ = lib.record_info("fix", False, root)
        self.assertEqual(folder.stat().st_mode & 0o777, 0o700)
        self.assertEqual((folder / "info.json").stat().st_mode & 0o777, 0o600)

    def test_report_records_worker_tool(self):
        root = s.new_repo()
        folder, info = lib.record_info("fix", False, root, "codex")
        self.assertEqual(info["tool"], "codex")
        self.assertEqual(lib.read_info(folder)["tool"], "codex")


if __name__ == "__main__":
    unittest.main()
