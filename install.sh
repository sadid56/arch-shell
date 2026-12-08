#!/usr/bin/env bash

set -euo pipefail

REPO_URL="https://github.com/sadid56/arch-shell.git"

# Read interactive input even when executed via curl ... | bash
prompt_read() {
  local __var="$1"
  local __prompt="$2"
  if [ -r /dev/tty ]; then
    read -r -p "$__prompt" "$__var" </dev/tty || { echo; exit 1; }
  else
    read -r -p "$__prompt" "$__var" || { echo; exit 1; }
  fi
}

# 1️⃣ Enforce Arch Linux only
check_arch_linux() {
  local ID=""
  local ID_LIKE=""
  local PRETTY_NAME=""

  if [ -f /etc/os-release ]; then
    # shellcheck disable=SC1091
    . /etc/os-release
  fi

  if [[ "${ID:-}" == "arch" || "${ID_LIKE:-}" == *"arch"* || -f /etc/arch-release ]] && command -v pacman >/dev/null 2>&1; then
    echo "Arch Linux detected (${PRETTY_NAME:-Arch Linux}). Proceeding..."
  else
    local detected_os="${PRETTY_NAME:-$(uname -s)}"
    echo "Error: These dotfiles are strictly for Arch Linux only." >&2
    echo "Detected OS: ${detected_os}" >&2
    echo "Other Linux distributions and operating systems are not supported." >&2
    exit 1
  fi
}

check_arch_linux

# 2️⃣ Resolve DOTFILES_DIR
SCRIPT_PATH="${BASH_SOURCE[0]:-}"
SCRIPT_DIR=""
if [ -n "$SCRIPT_PATH" ] && [ -f "$SCRIPT_PATH" ]; then
  SCRIPT_DIR="$(cd "$(dirname "$SCRIPT_PATH")" && pwd)"
fi

if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/.zshrc" ] && [ -d "$SCRIPT_DIR/fish" ] && [ -d "$SCRIPT_DIR/kitty" ] && [ -f "$SCRIPT_DIR/starship.toml" ]; then
  DOTFILES_DIR="$SCRIPT_DIR"
  echo "Using local arch-shell directory: $DOTFILES_DIR"
else
  DOTFILES_DIR="$HOME/arch-shell"
  if ! command -v git >/dev/null 2>&1; then
    echo "Installing git..."
    sudo pacman -Syu --needed --noconfirm git
  fi
  if [ ! -d "$DOTFILES_DIR" ]; then
    echo "Cloning arch-shell repo into $DOTFILES_DIR..."
    git clone "$REPO_URL" "$DOTFILES_DIR"
  else
    echo "arch-shell repo already exists at $DOTFILES_DIR. Pulling latest changes..."
    git -C "$DOTFILES_DIR" pull
  fi
fi

# 3️⃣ Prompt user to choose Zsh or Fish
SELECTED_SHELL=""
while true; do
  echo
  echo "Select which shell you want to set up:"
  echo "  1) Zsh  (Oh My Zsh + Powerlevel10k + plugins)"
  echo "  2) Fish (Starship prompt + FZF + custom functions & aliases)"
  prompt_read shell_choice "Enter your choice [1-2]: "
  case "$shell_choice" in
    1)
      SELECTED_SHELL="zsh"
      break
      ;;
    2)
      SELECTED_SHELL="fish"
      break
      ;;
    *)
      echo "Invalid selection. Please enter 1 for Zsh or 2 for Fish."
      ;;
  esac
done

echo "Selected shell: $SELECTED_SHELL"

# Prompt whether to install optional syscheck health overview script
INSTALL_SYSCHECK=false
echo
prompt_read syscheck_choice "Do you want to install the syscheck script (Arch Linux health overview)? [y/N]: "
if [[ "$syscheck_choice" =~ ^[Yy]$ ]]; then
  INSTALL_SYSCHECK=true
fi

# Prompt whether to install and set up tmux
INSTALL_TMUX=false
echo
prompt_read tmux_choice "Do you want to install and set up tmux? [y/N]: "
if [[ "$tmux_choice" =~ ^[Yy]$ ]]; then
  INSTALL_TMUX=true
fi

# 4️⃣ Automatically detect and install missing Arch Linux packages via pacman
COMMON_PKGS=(neovim kitty git curl wget fzf ripgrep fd unzip gcc lazygit wl-clipboard ttf-jetbrains-mono-nerd nodejs npm fastfetch cava htop zoxide)
if [ "$SELECTED_SHELL" = "zsh" ]; then
  SHELL_PKGS=(zsh lsd)
else
  SHELL_PKGS=(fish starship)
fi

REQUIRED_PKGS=("${COMMON_PKGS[@]}" "${SHELL_PKGS[@]}")
if [ "$INSTALL_SYSCHECK" = true ]; then
  REQUIRED_PKGS+=(python pacman-contrib)
fi
if [ "$INSTALL_TMUX" = true ]; then
  REQUIRED_PKGS+=(tmux)
fi
MISSING_PKGS=()
for pkg in "${REQUIRED_PKGS[@]}"; do
  if ! pacman -Qi "$pkg" >/dev/null 2>&1; then
    MISSING_PKGS+=("$pkg")
  fi
done

echo
if [ "${#MISSING_PKGS[@]}" -eq 0 ]; then
  echo "All required packages for $SELECTED_SHELL are already installed."
else
  echo "Installing missing Arch packages: ${MISSING_PKGS[*]}"
  sudo pacman -Syu --needed --noconfirm "${MISSING_PKGS[@]}"
fi

if command -v fc-cache >/dev/null 2>&1; then
  fc-cache -f >/dev/null 2>&1 || true
fi

# 5️⃣ Backup helper & common symlinks
backup() {
  for file in "$@"; do
    if [ -L "$file" ]; then
      echo "Removing existing symlink: $file"
      rm "$file"
    elif [ -e "$file" ]; then
      local backup_path="${file}.backup"
      if [ -e "$backup_path" ]; then
        backup_path="${file}.backup.$(date +%Y%m%d_%H%M%S)"
      fi
      echo "Backing up $file to $backup_path"
      mv "$file" "$backup_path"
    fi
  done
}

mkdir -p "$HOME/.config"

echo
echo "Backing up and symlinking common configs (nvim, kitty, fastfetch, cava, htop)..."
backup "$HOME/.config/nvim" "$HOME/.config/kitty" "$HOME/.config/fastfetch" "$HOME/.config/cava" "$HOME/.config/htop"
ln -sfn "$DOTFILES_DIR/nvim" "$HOME/.config/nvim"
ln -sfn "$DOTFILES_DIR/kitty" "$HOME/.config/kitty"
ln -sfn "$DOTFILES_DIR/fastfetch" "$HOME/.config/fastfetch"
ln -sfn "$DOTFILES_DIR/cava" "$HOME/.config/cava"
ln -sfn "$DOTFILES_DIR/htop" "$HOME/.config/htop"

if [ "$INSTALL_TMUX" = true ]; then
  echo "Backing up and symlinking tmux config..."
  backup "$HOME/.config/tmux"
  ln -sfn "$DOTFILES_DIR/tmux" "$HOME/.config/tmux"
fi

# Helper to set default shell safely
set_default_shell() {
  local shell_name="$1"
  local shell_path
  shell_path="$(command -v "$shell_name" || true)"

  if [ -z "$shell_path" ]; then
    echo "Warning: $shell_name binary not found in PATH. Skipping default shell change."
    return 0
  fi

  local current_shell
  current_shell="$(getent passwd "$USER" | cut -d: -f7 || echo "${SHELL:-}")"

  if [ "$current_shell" != "$shell_path" ]; then
    if ! grep -qxF "$shell_path" /etc/shells 2>/dev/null; then
      echo "Adding $shell_path to /etc/shells..."
      echo "$shell_path" | sudo tee -a /etc/shells >/dev/null
    fi
    echo "Setting $shell_name ($shell_path) as default shell..."
    chsh -s "$shell_path"
  else
    echo "$shell_name is already your default shell."
  fi
}

# 6️⃣ Shell-specific installation
if [ "$SELECTED_SHELL" = "zsh" ]; then
  echo
  echo "Setting up Zsh..."
  backup "$HOME/.zshrc"

  if [ ! -d "$HOME/.oh-my-zsh" ]; then
    echo "Installing Oh My Zsh..."
    RUNZSH=no CHSH=no KEEP_ZSHRC=yes sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)" "" --unattended
  else
    echo "Oh My Zsh already installed."
  fi

  ln -sfn "$DOTFILES_DIR/.zshrc" "$HOME/.zshrc"

  ZSH_CUSTOM="${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}"
  mkdir -p "$ZSH_CUSTOM/plugins" "$ZSH_CUSTOM/themes"

  if [ ! -d "$ZSH_CUSTOM/plugins/zsh-autosuggestions" ]; then
    echo "Installing zsh-autosuggestions..."
    git clone https://github.com/zsh-users/zsh-autosuggestions "$ZSH_CUSTOM/plugins/zsh-autosuggestions"
  fi

  if [ ! -d "$ZSH_CUSTOM/plugins/zsh-syntax-highlighting" ]; then
    echo "Installing zsh-syntax-highlighting..."
    git clone https://github.com/zsh-users/zsh-syntax-highlighting.git "$ZSH_CUSTOM/plugins/zsh-syntax-highlighting"
  fi

  if [ ! -d "$ZSH_CUSTOM/themes/powerlevel10k" ]; then
    echo "Installing powerlevel10k theme..."
    git clone --depth=1 https://github.com/romkatv/powerlevel10k.git "$ZSH_CUSTOM/themes/powerlevel10k"
  fi

  if [ "$INSTALL_SYSCHECK" = true ]; then
    cat <<EOF > "$HOME/.zsh_syscheck"
syscheck() {
  if ! command -v python3 >/dev/null 2>&1; then
    echo "syscheck requires python3 (Arch package: python)." >&2
    return 2
  fi
  command python3 -I -B "$DOTFILES_DIR/scripts/syscheck.py" "\$@"
}
EOF
  else
    rm -f "$HOME/.zsh_syscheck"
  fi

  set_default_shell zsh

  echo
  echo "arch-shell installation complete (Zsh)! 🎉"
  echo "Please restart your terminal or re-login to apply your Zsh configuration."
else
  echo
  echo "Setting up Fish + Starship..."
  backup "$HOME/.config/fish" "$HOME/.config/starship.toml"

  ln -sfn "$DOTFILES_DIR/fish" "$HOME/.config/fish"
  ln -sfn "$DOTFILES_DIR/starship.toml" "$HOME/.config/starship.toml"

  if [ "$INSTALL_SYSCHECK" = true ]; then
    mkdir -p "$HOME/.config/fish/functions"
    cat <<EOF > "$HOME/.config/fish/functions/syscheck.fish"
function syscheck --description "Read-only Arch Linux health overview"
    if not command -q python3
        echo "syscheck requires python3 (Arch package: python)." >&2
        return 2
    end
    command python3 -I -B "$DOTFILES_DIR/scripts/syscheck.py" \$argv
end
EOF
  else
    rm -f "$HOME/.config/fish/functions/syscheck.fish"
  fi

  set_default_shell fish

  echo
  echo "arch-shell installation complete (Fish + Starship)! 🎉"
  echo "Please restart your terminal or re-login to apply your Fish configuration."
fi
