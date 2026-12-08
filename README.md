# ⚡ arch-shell

> Modern, productive **Arch Linux-only** terminal setup. Choose between **Zsh** (Oh My Zsh + Powerlevel10k) or **Fish** (Starship + FZF), along with Neovim, Kitty, Fastfetch, Cava, Htop, Zoxide, and optional Tmux.

[![OS: Arch Linux](https://img.shields.io/badge/OS-Arch%20Linux-1793d1.svg?logo=arch-linux&logoColor=white)](https://archlinux.org/)
[![Shell: Zsh](https://img.shields.io/badge/Shell-Zsh-blue.svg)](https://www.zsh.org/)
[![Shell: Fish](https://img.shields.io/badge/Shell-Fish-green.svg)](https://fishshell.com/)
[![Prompt: Starship](https://img.shields.io/badge/Prompt-Starship-dd0b78.svg)](https://starship.rs/)
[![Neovim](https://img.shields.io/badge/Editor-Neovim-57a143.svg)](https://neovim.io/)
[![Kitty](https://img.shields.io/badge/Terminal-Kitty-ff79c6.svg)](https://sw.kovidgoyal.net/kitty/)

<p align="center">
  <img src="assets/theme.png" alt="Theme Screenshot" width="49%" />
  <img src="assets/image.png" alt="Setup Screenshot" width="49%" />
</p>

---

## 📝 About

> **Arch Linux Only:** These dotfiles and installer are built **exclusively for Arch Linux** (and Arch-based systems using `pacman`). Other Linux distributions are not supported and `install.sh` will exit if run on a non-Arch OS.

This repository includes:

- Interactive shell choice during installation:
  - **Zsh**: Oh My Zsh, Powerlevel10k theme, `zsh-autosuggestions`, `zsh-syntax-highlighting`, FZF key bindings, `zoxide`, `lsd` aliases, and productivity helpers (`mkcd`, `extract`, `fcd`, `fkill`, `fv`, `ports`, `myip`, Git/Docker aliases)
  - **Fish**: Starship single-line prompt, Catppuccin syntax highlighting, FZF bindings, `zoxide`, and the same productivity functions/aliases
- Modern **Kitty** terminal configuration (`kitty.conf` + `no-preference-theme.auto.conf`)
- Productivity-focused **Neovim** configuration (LazyVim-based)
- Fast system overview with **Fastfetch**
- Terminal audio visualizer with **Cava** (`config`, shaders, and themes)
- Custom **htop** system monitor layout (`htop/htoprc`)
- Optional **Tmux** setup (`tmux/tmux.conf` with Catppuccin Mocha status bar, `Ctrl-a` prefix, vim navigation, and `wl-copy` support), prompted during install
- Optional **`syscheck`** command: read-only Arch Linux system health overview (`scripts/syscheck.py`), installed into your chosen shell on request

---

## ⚠️ Before You Start

**Important:** The installer backs up existing configuration files before creating symlinks:

- Common configs:
  ```bash
  ~/.config/nvim      -> ~/.config/nvim.backup
  ~/.config/kitty     -> ~/.config/kitty.backup
  ~/.config/fastfetch -> ~/.config/fastfetch.backup
  ~/.config/cava      -> ~/.config/cava.backup
  ~/.config/htop      -> ~/.config/htop.backup
  ```
- Optional Tmux (if Tmux is selected):
  ```bash
  ~/.config/tmux      -> ~/.config/tmux.backup
  ```
- Zsh (if Zsh is selected):
  ```bash
  ~/.zshrc -> ~/.zshrc.backup
  ```
- Fish (if Fish is selected):
  ```bash
  ~/.config/fish          -> ~/.config/fish.backup
  ~/.config/starship.toml -> ~/.config/starship.toml.backup
  ```

Make sure you don’t have unsaved changes in your configs before running the installer.

---

## 🛠️ Dependencies (Arch Linux Only)

No manual installation is required — `./install.sh` automatically detects missing packages and installs the common packages plus the packages for whichever shell you select (**Zsh** or **Fish**) via `pacman`.

For reference, the managed packages are:

- **Common packages:** `neovim`, `kitty`, `git`, `curl`, `wget`, `fzf`, `ripgrep`, `fd`, `unzip`, `gcc`, `lazygit`, `wl-clipboard`, `ttf-jetbrains-mono-nerd`, `nodejs`, `npm`, `fastfetch`, `cava`, `htop`, `zoxide`
- **If using Zsh:** `zsh`, `lsd`
- **If using Fish:** `fish`, `starship`
- **If enabling `syscheck`:** `python`, `pacman-contrib`
- **If enabling `tmux`:** `tmux`

---

## 🚀 Installation

### Step 1: Clone and Run Installer

```bash
git clone https://github.com/sadid56/arch-shell.git ~/arch-shell
cd ~/arch-shell
./install.sh
```

During installation, the script will:

1. Verify that the system is **Arch Linux** (exits immediately on non-Arch systems).
2. Ask you to choose between **Zsh** or **Fish**, whether you want to install the optional **`syscheck`** Arch Linux health overview script, and whether you want to install and set up **`tmux`**.
3. Automatically detect missing common packages, the selected shell's packages (`zsh` + `lsd` or `fish` + `starship`), and optional packages (`python` + `pacman-contrib` for `syscheck`, `tmux` if selected), installing them via `pacman`.
4. Back up existing configs and symlink `nvim`, `kitty`, `fastfetch`, `cava`, `htop` (plus `tmux` if selected), and the chosen shell config (`.zshrc` or `fish` + `starship.toml`).
5. Install the `syscheck` shell function into `~/.zsh_syscheck` (for Zsh) or `~/.config/fish/functions/syscheck.fish` (for Fish) if selected.
6. For **Zsh**, install Oh My Zsh, `zsh-autosuggestions`, `zsh-syntax-highlighting`, and `powerlevel10k`.
7. Set your selected shell (`zsh` or `fish`) as the default login shell.

### Optional: Using `syscheck`

If you opted in during `./install.sh`, run `syscheck` in your terminal for a read-only Arch Linux health report:

```bash
syscheck           # local system, storage, package, and security checks
syscheck --online  # also check live updates, AUR/Flatpak, advisories, mirror, and Arch news
syscheck --deep    # also verify all package-owned file paths on disk
```

### Step 2: Restart Terminal

After installation completes, restart your terminal (or re-login) for the new shell and theme to take effect.

### 🎨 Optional: Powerlevel10k Configuration (Zsh only)

When you first start Zsh after installation, Powerlevel10k will guide you through a setup wizard for a personalized prompt.

---

## 🧹 Uninstallation

To uninstall the configurations and revert changes:

```bash
cd ~/arch-shell
./uninstall.sh
```

This script will:

- Remove configuration symlinks (plus any generated `syscheck` helper) and restore your `.backup` files (`~/.zshrc`, `~/.config/fish`, `~/.config/starship.toml`, `~/.config/nvim`, `~/.config/kitty`, `~/.config/fastfetch`, `~/.config/cava`, `~/.config/htop`, `~/.config/tmux`).
- Clean up Zsh custom plugins and Powerlevel10k configuration/caches (if present).
- Optionally remove Oh My Zsh (if present).
- Optionally revert your default shell from Zsh or Fish back to Bash.
- Optionally delete the cloned `~/arch-shell` repository.

# Thanks For Explore Me 😍
