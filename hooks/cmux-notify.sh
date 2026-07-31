#!/bin/bash
# cmux notification hook for Claude Code
# Sends desktop notifications + sidebar status when tasks complete or fail

# Skip if not in cmux
[ -S /tmp/cmux.sock ] || exit 0

EVENT=$(cat)
EVENT_TYPE=$(echo "$EVENT" | jq -r '.hook_event_name // "unknown"')
TOOL=$(echo "$EVENT" | jq -r '.tool_name // ""')
TOOL_INPUT=$(echo "$EVENT" | jq -r '.tool_input.command // ""')
STDOUT=$(echo "$EVENT" | jq -r '.tool_result.stdout // ""')
STDERR=$(echo "$EVENT" | jq -r '.tool_result.stderr // ""')
EXIT_CODE=$(echo "$EVENT" | jq -r '.tool_result.exit_code // "0"')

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
                    # Test command
                    if [ "$EXIT_CODE" != "0" ] || echo "$COMBINED" | grep -qiE '(FAIL|failed|error|ERR)'; then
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
