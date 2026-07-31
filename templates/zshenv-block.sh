# 에이전트 툴(Claude Code Bash, LSP 플러그인)은 비대화형 셸을 쓴다.
# .zshrc 는 대화형 전용이라 거기 둔 PATH 는 에이전트에게 보이지 않는다.
# 에이전트가 찾아야 하는 바이너리 경로는 반드시 여기(.zshenv)에 둔다.
#
# 주의: .zshenv 는 .zprofile/.zshrc 보다 먼저 실행된다. 여기서는 다른 툴이
# PATH 에 올려주는 바이너리(go, brew 등)를 호출할 수 있다고 가정하지 않는다.

# Go 툴체인 — gopls-lsp 플러그인이 gopls 를 PATH 에서 찾는다.
_agents_gobin="${GOPATH:-$HOME/go}/bin"
if [ -d "$_agents_gobin" ]; then
  case ":$PATH:" in
    *":$_agents_gobin:"*) ;;
    *) export PATH="$_agents_gobin:$PATH" ;;
  esac
fi
unset _agents_gobin
