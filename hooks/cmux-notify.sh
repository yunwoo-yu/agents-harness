#!/bin/bash
# cmux notification hook for Claude Code
# Sends desktop notifications + sidebar status when tasks complete or fail

# Skip if not in cmux. 소켓 경로는 테스트에서 덮어쓸 수 있게 변수로 둔다.
CMUX_SOCK="${CMUX_SOCK:-/tmp/cmux.sock}"
[ -S "$CMUX_SOCK" ] || exit 0

EVENT=$(cat)
EVENT_TYPE=$(echo "$EVENT" | jq -r '.hook_event_name // "unknown"')
TOOL=$(echo "$EVENT" | jq -r '.tool_name // ""')
TOOL_INPUT=$(echo "$EVENT" | jq -r '.tool_input.command // ""')

# Claude Code 는 PostToolUse 페이로드에 tool_response 를 넣는다.
# 과거/타 하네스 호환을 위해 tool_result 도 함께 본다. 필드명이 바뀌어도
# 훅이 조용히 무력화되지 않도록 양쪽을 모두 조회한다.
STDOUT=$(echo "$EVENT" | jq -r '(.tool_response.stdout // .tool_result.stdout // "")')
STDERR=$(echo "$EVENT" | jq -r '(.tool_response.stderr // .tool_result.stderr // "")')
EXIT_CODE=$(echo "$EVENT" | jq -r '
  (.tool_response.exit_code // .tool_response.exitCode //
   .tool_result.exit_code   // .tool_result.exitCode   // 0) | tostring')

case "$EVENT_TYPE" in
    "Stop")
        cmux notify --title "Claude Code" --body "Session complete"
        cmux set-status "claude" "✅ done" 2>/dev/null
        cmux log success "Session complete" 2>/dev/null
        ;;
    "PostToolUse")
        case "$TOOL" in
            "Task")
                cmux notify --title "Claude Code" --body "Agent finished"
                cmux set-status "claude" "✅ agent done" 2>/dev/null
                ;;
            "Bash")
                # Detect test/build/lint failures from output
                COMBINED="$STDOUT$STDERR"

                if echo "$TOOL_INPUT" | grep -qiE '(vitest|jest|pytest|go test|cargo test|npm test)'; then
                    # Test command.
                    # 실패 판정은 exit code 우선. 내용 매칭은 exit code 가 페이로드에
                    # 없을 때의 폴백이며, 통과 출력에도 흔한 'error'/'failed' 단어에
                    # 걸리지 않도록 실패 요약 형태만 좁게 본다.
                    if [ "$EXIT_CODE" != "0" ] || echo "$COMBINED" | grep -qE \
                        '([0-9]+ (failed|failing)|Tests:.*failed|FAIL[[:space:]]|--- FAIL|test result: FAILED)'; then
                        cmux set-status "claude" "❌ test fail" 2>/dev/null
                        cmux log error "Tests failed" 2>/dev/null
                    else
                        cmux set-status "claude" "✅ tests pass" 2>/dev/null
                        cmux log success "Tests passed" 2>/dev/null
                    fi
                elif echo "$TOOL_INPUT" | grep -qiE '(tsc|typecheck|type-check)'; then
                    # Type check
                    if [ "$EXIT_CODE" != "0" ]; then
                        cmux set-status "claude" "❌ type error" 2>/dev/null
                        cmux log error "Type check failed" 2>/dev/null
                    fi
                elif echo "$TOOL_INPUT" | grep -qiE '(eslint|biome|ruff|lint)'; then
                    # Linter
                    if [ "$EXIT_CODE" != "0" ]; then
                        cmux set-status "claude" "⚠️ lint fail" 2>/dev/null
                        cmux log warning "Lint issues found" 2>/dev/null
                    fi
                elif echo "$TOOL_INPUT" | grep -qiE '(npm run build|next build|vite build)'; then
                    # Build
                    if [ "$EXIT_CODE" != "0" ]; then
                        cmux notify --title "Build Failed" --body "Check terminal"
                        cmux set-status "claude" "❌ build fail" 2>/dev/null
                        cmux log error "Build failed" 2>/dev/null
                    else
                        cmux set-status "claude" "✅ build ok" 2>/dev/null
                        cmux log success "Build succeeded" 2>/dev/null
                    fi
                fi
                ;;
        esac
        ;;
esac
