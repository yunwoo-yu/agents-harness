# RTK - Rust Token Killer

**Usage**: Token-optimized CLI proxy (60-90% savings on dev operations)

> 이 파일은 **온디맨드**다. 어느 툴에서도 상시 import 하지 않는다.
> 일상 사용에 필요한 것(메타 커맨드·proxy·훅 동작)은 `AGENTS.md` 의 rtk 섹션에 있다.
> 여기는 설치가 의심될 때 여는 진단 문서다.

## Meta Commands (always use rtk directly)

```bash
rtk gain              # Show token savings analytics
rtk gain --history    # Show command usage history with savings
rtk discover          # Analyze Claude Code history for missed opportunities
rtk proxy <cmd>       # Execute raw command without filtering (for debugging)
```

## Installation Verification

```bash
rtk --version         # Should show: rtk X.Y.Z
rtk gain              # Should work (not "command not found")
which rtk             # Verify correct binary
```

⚠️ **Name collision**: If `rtk gain` fails, you may have reachingforthejack/rtk (Rust Type Kit) installed instead.

## Hook-Based Usage

All other commands are automatically rewritten by the Claude Code hook.
Example: `git status` → `rtk git status` (transparent, 0 tokens overhead)

훅은 재작성한 **읽기 전용** 명령에 `permissionDecision: "allow"` 를 함께 반환한다
(실측: `git status`, `ls`, `grep`, `vitest`, `tsc --noEmit` 등). 즉 그 명령들은
`settings.json` 의 `permissions.allow` 와 무관하게 통과한다.
`git push --force` 나 `curl ... | sh` 는 재작성만 하고 허용은 하지 않으며,
`rm -rf` · `chmod` · `git reset --hard` · `git clean` 에는 아예 개입하지 않는다.

`rtk gain` / `rtk discover` 같은 메타 커맨드는 훅이 재작성하지 않는다 —
이중 래핑은 훅이 이미 막고 있으므로 그냥 그대로 실행하면 된다.
