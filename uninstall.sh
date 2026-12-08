#!/usr/bin/env bash

set -euo pipefail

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

# Check if the active/parent shell is Zsh or Fish
PARENT_SHELL="$(ps -o comm= -p "$PPID" 2>/dev/null || echo "")"
if [[ "$PARENT_SHELL" == *"zsh"* || "$PARENT_SHELL" == *"fish"* ]] || [ -n "${ZSH_VERSION:-}" ] || [ -n "${FISH_VERSION:-}" ]; then
  echo "⚠️ Warning: You are running this script from a Zsh or Fish session."
  echo "Since this script uninstalls your shell configurations,"
  echo "it is highly recommended to switch your active session to Bash first."
  echo
  echo "To switch to Bash, please run:"
  echo "  exec bash"
  echo
  prompt_read exit_for_bash "Would you like to exit now to switch to Bash? [Y/n]: "
  if [[ ! "$exit_for_bash" =~ ^[Nn]$ ]]; then
    echo "Exiting. Please run 'exec bash' and then rerun the uninstaller."
    exit 0
  fi
  echo
fi

# Resolve DOTFILES_DIR
SCRIPT_PATH="${BASH_SOURCE[0]:-}"
SCRIPT_DIR=""
if [ -n "$SCRIPT_PATH" ] && [ -f "$SCRIPT_PATH" ]; then
  SCRIPT_DIR="$(cd "$(dirname "$SCRIPT_PATH")" && pwd)"
fi

if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/.zshrc" ] && [ -d "$SCRIPT_DIR/fish" ]; then
  DOTFILES_DIR="$SCRIPT_DIR"
else
  DOTFILES_DIR="$HOME/arch-shell"
fi

ZSH_CUSTOM="${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}"

echo "============================================="
echo "  arch-shell Uninstaller 🧹"
echo "============================================="
echo

# Helper function to safely restore backups or clean up symlinks
restore_backup() {
  local target="$1"
  local backup="${target}.backup"

  # Skip quietly if neither target nor backup exists
  if [ ! -L "$target" ] && [ ! -e "$target" ] && [ ! -e "$backup" ]; then
    return 0
  fi

  if [ -L "$target" ]; then
    echo "-> Removing symlink: $target"
    rm "$target"
  elif [ -e "$target" ]; then
    echo "-> [Warning] $target exists but is not a symlink. Keeping as-is."
  fi

  if [ -e "$backup" ]; then
    if [ -e "$target" ]; then
      echo "-> [Warning] $target already exists; keeping backup at $backup"
    else
      echo "-> Restoring backup: $backup -> $target"
      mv "$backup" "$target"
    fi
  else
    echo "-> No backup found for $target"
  fi
}

# 1. Clean up optional syscheck helpers and restore configuration backups
echo "1️⃣ Restoring original configuration files..."
if [ -f "$HOME/.zsh_syscheck" ]; then
  echo "-> Removing optional syscheck Zsh helper: $HOME/.zsh_syscheck"
  rm -f "$HOME/.zsh_syscheck"
fi
if [ -L "$HOME/.config/fish" ] && [ -f "$HOME/.config/fish/functions/syscheck.fish" ]; then
  echo "-> Removing optional syscheck Fish function: $HOME/.config/fish/functions/syscheck.fish"
  rm -f "$HOME/.config/fish/functions/syscheck.fish"
fi
restore_backup "$HOME/.zshrc"
restore_backup "$HOME/.config/fish"
restore_backup "$HOME/.config/starship.toml"
restore_backup "$HOME/.config/nvim"
restore_backup "$HOME/.config/kitty"
restore_backup "$HOME/.config/fastfetch"
restore_backup "$HOME/.config/cava"
restore_backup "$HOME/.config/htop"
restore_backup "$HOME/.config/tmux"
echo "Configuration cleanup completed."
echo

# 2. Remove Oh My Zsh plugins/theme and Powerlevel10k files if present
PLUGINS_TO_REMOVE=(
  "$ZSH_CUSTOM/plugins/zsh-autosuggestions"
  "$ZSH_CUSTOM/plugins/zsh-syntax-highlighting"
  "$ZSH_CUSTOM/themes/powerlevel10k"
)

found_zsh_extras=false
for path in "${PLUGINS_TO_REMOVE[@]}"; do
  if [ -d "$path" ]; then
    found_zsh_extras=true
    break
  fi
done
if [ -f "$HOME/.p10k.zsh" ] || ls "$HOME/.cache"/p10k* >/dev/null 2>&1; then
  found_zsh_extras=true
fi

if [ "$found_zsh_extras" = true ]; then
  echo "2️⃣ Cleaning up Zsh custom plugins, theme, and Powerlevel10k files..."
  for path in "${PLUGINS_TO_REMOVE[@]}"; do
    if [ -d "$path" ]; then
      echo "-> Removing: $path"
      rm -rf "$path"
    fi
  done

  if [ -f "$HOME/.p10k.zsh" ]; then
    echo "-> Removing Powerlevel10k configuration file: $HOME/.p10k.zsh"
    rm -f "$HOME/.p10k.zsh"
  fi

  if ls "$HOME/.cache"/p10k* >/dev/null 2>&1; then
    echo "-> Removing Powerlevel10k cache files..."
    rm -rf "$HOME/.cache"/p10k*
  fi

  echo "Zsh custom plugins and Powerlevel10k configuration cleaned up."
  echo
fi

# 3. Ask to completely remove Oh My Zsh if it exists
if [ -d "$HOME/.oh-my-zsh" ]; then
  prompt_read rm_omz "❓ Would you like to completely remove Oh My Zsh? [y/N]: "
  if [[ "$rm_omz" =~ ^[Yy]$ ]]; then
    if [ -f "$HOME/.oh-my-zsh/tools/uninstall.sh" ]; then
      echo "Running Oh My Zsh uninstaller..."
      if [ -r /dev/tty ]; then
        sh "$HOME/.oh-my-zsh/tools/uninstall.sh" </dev/tty
      else
        sh "$HOME/.oh-my-zsh/tools/uninstall.sh"
      fi
    else
      echo "Removing ~/.oh-my-zsh..."
      rm -rf "$HOME/.oh-my-zsh"
    fi
    rm -f "$HOME"/.zcompdump*
  fi
  echo
fi

# 4. Ask to revert default shell to Bash if currently Zsh or Fish
CURRENT_SHELL="$(getent passwd "$USER" 2>/dev/null | cut -d: -f7 || echo "${SHELL:-}")"
if [[ "$CURRENT_SHELL" == *"zsh"* || "$CURRENT_SHELL" == *"fish"* ]]; then
  prompt_read revert_shell "❓ Your default shell is currently $CURRENT_SHELL. Revert to Bash? [y/N]: "
  if [[ "$revert_shell" =~ ^[Yy]$ ]]; then
    BASH_PATH="/bin/bash"
    if [ -f "/usr/bin/bash" ]; then
      BASH_PATH="/usr/bin/bash"
    fi
    echo "Reverting default shell to $BASH_PATH..."
    chsh -s "$BASH_PATH"
  fi
  echo
fi

# 5. Ask to delete the cloned dotfiles directory
REAL_DOTFILES_DIR="$(cd "$DOTFILES_DIR" 2>/dev/null && pwd || true)"
CURRENT_DIR="$(pwd)"

if [ -d "$DOTFILES_DIR" ]; then
  prompt_read rm_repo "❓ Would you like to delete the cloned arch-shell repository at $DOTFILES_DIR? [y/N]: "
  if [[ "$rm_repo" =~ ^[Yy]$ ]]; then
    if [ "$CURRENT_DIR" = "$REAL_DOTFILES_DIR" ]; then
      echo "⚠️ You are currently running the uninstall script from inside $DOTFILES_DIR."
      echo "We cannot delete it automatically while running. Please run this command after the script finishes:"
      echo "  rm -rf $DOTFILES_DIR"
    else
      echo "Removing $DOTFILES_DIR..."
      rm -rf "$DOTFILES_DIR"
    fi
  fi
  echo
fi

echo "============================================="
echo "  arch-shell uninstallation complete! 🎉"
echo "  Please restart your terminal session."
echo "============================================="
