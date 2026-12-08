fastfetch -c $HOME/.config/fastfetch/config-pokemon.jsonc

# Enable Powerlevel10k instant prompt. Should stay close to the top of ~/.zshrc.
# Initialization code that may require console input (password prompts, [y/n]
# confirmations, etc.) must go above this block; everything else may go below.
if [[ -r "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh" ]]; then
  source "${XDG_CACHE_HOME:-$HOME/.cache}/p10k-instant-prompt-${(%):-%n}.zsh"
fi

## Complete ZSH setup

export ZSH="$HOME/.oh-my-zsh"

ZSH_THEME="powerlevel10k/powerlevel10k"

plugins=(
    git
    zsh-autosuggestions
    zsh-syntax-highlighting
)

source $ZSH/oh-my-zsh.sh

# Environment Variables
export EDITOR="nvim"
export VISUAL="nvim"
export TERMINAL="kitty"

# Fuzzy Finder (FZF) Integration
if command -v fzf >/dev/null 2>&1; then
  source <(fzf --zsh)

  export FZF_DEFAULT_OPTS="--height 45% --layout=reverse --border rounded --prompt='󰍉 ' --pointer='󰁔 ' --marker='󰄬 ' --color=bg+:#2b2a27,fg+:#f0dede,hl:#89b4fa,hl+:#a6e3a1,pointer:#89b4fa,prompt:#89b4fa,border:#45475a,info:#6c7086"
  export FZF_DEFAULT_COMMAND="find . -maxdepth 5 -not -path '*/.*'"
  export FZF_CTRL_T_COMMAND="$FZF_DEFAULT_COMMAND"
  export FZF_ALT_C_COMMAND="find . -maxdepth 4 -type d -not -path '*/.*'"
fi

# Zoxide (Smart cd) Integration
if command -v zoxide >/dev/null 2>&1; then
  eval "$(zoxide init zsh)"
fi

HISTFILE=~/.zsh_history
HISTSIZE=10000
SAVEHIST=10000
setopt appendhistory

# Helpful Productivity Functions (ported from Fish)
mkcd() {
  mkdir -p "$@" && cd "$1"
}

extract() {
  if [[ -f "$1" ]]; then
    case "$1" in
      *.tar.bz2|*.tbz2) tar xjf "$1" ;;
      *.tar.gz|*.tgz)   tar xzf "$1" ;;
      *.tar.xz|*.txz)   tar xJf "$1" ;;
      *.bz2)            bunzip2 "$1" ;;
      *.rar)            unrar x "$1" ;;
      *.gz)             gunzip "$1" ;;
      *.tar)            tar xf "$1" ;;
      *.zip)            unzip "$1" ;;
      *.7z)             7z x "$1" ;;
      *)                echo "Unknown archive format: $1" ;;
    esac
  else
    echo "'$1' is not a valid file"
  fi
}

gi() {
  local IFS=","
  curl -sL "https://www.toptal.com/developers/gitignore/api/$*"
}

ports() {
  sudo ss -tulpn | grep LISTEN
}

myip() {
  echo -e "\033[1;34mLocal IP:\033[0m $(ip -br a | grep UP | awk '{print $3}')"
  echo -e "\033[1;32mPublic IP:\033[0m $(curl -s ifconfig.me)"
}

fcd() {
  local dir
  dir="$(find . -maxdepth 4 -type d -not -path '*/.*' 2>/dev/null | fzf --prompt="󰉋 Jump to: ")"
  if [[ -n "$dir" ]]; then
    cd "$dir"
  fi
}

fkill() {
  local pid
  pid="$(ps -ef | sed 1d | fzf -m --prompt="󰅖 Kill Process: " | awk '{print $2}')"
  if [[ -n "$pid" ]]; then
    echo "$pid" | xargs kill -9
    echo "Terminated PID(s): $pid"
  fi
}

fv() {
  local file
  file="$(fzf --prompt="󰈔 Open with Neovim: ")"
  if [[ -n "$file" ]]; then
    nvim "$file"
  fi
}

# Useful Aliases
alias c='clear'
alias cls='clear'
alias q='exit'
alias v='nvim'
alias vi='nvim'
alias nv='nvim'
alias clip='wl-copy'

# Git Quick Aliases
alias g='git'
alias gs='git status -sb'
alias ga='git add'
alias gaa='git add -A'
alias gc='git commit -m'
alias gp='git push'
alias gpl='git pull'
alias gl='git log --oneline --graph --decorate -n 10'
alias gd='git diff'
alias gco='git checkout'
alias gb='git branch'

# Docker Shortcuts
alias d='docker'
alias dc='docker compose'
alias dps="docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'"

# Node / Package Managers
alias pn='pnpm'
alias yr='yarn'

# Set-up icons for files/directories in terminal using lsd
alias ls='lsd'
alias l='ls -l'
alias la='ls -a'
alias lla='ls -la'
alias lt='ls --tree'

# To customize prompt, run `p10k configure` or edit ~/.p10k.zsh.
[[ ! -f ~/.p10k.zsh ]] || source ~/.p10k.zsh

# Added by Antigravity CLI installer
export PATH="$HOME/.local/bin:$PATH"

# Optional syscheck function (installed via install.sh)
[[ -f "$HOME/.zsh_syscheck" ]] && source "$HOME/.zsh_syscheck"
