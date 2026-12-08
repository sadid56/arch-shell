<div align="center">

# ⚡ arch-shell

**Modern, automated terminal & developer shell environment built exclusively for Arch Linux.**

[![OS: Arch Linux](https://img.shields.io/badge/OS-Arch%20Linux-1793d1.svg?style=flat-square&logo=arch-linux&logoColor=white)](https://archlinux.org/)
[![Shell: Zsh](https://img.shields.io/badge/Shell-Zsh-blue.svg?style=flat-square&logo=zsh&logoColor=white)](https://www.zsh.org/)
[![Shell: Fish](https://img.shields.io/badge/Shell-Fish-4eaa25.svg?style=flat-square&logo=gnu-bash&logoColor=white)](https://fishshell.com/)
[![Prompt: Starship](https://img.shields.io/badge/Prompt-Starship-dd0b78.svg?style=flat-square&logo=starship&logoColor=white)](https://starship.rs/)
[![Editor: Neovim](https://img.shields.io/badge/Editor-Neovim-57a143.svg?style=flat-square&logo=neovim&logoColor=white)](https://neovim.io/)
[![Terminal: Kitty](https://img.shields.io/badge/Terminal-Kitty-ff79c6.svg?style=flat-square)](https://sw.kovidgoyal.net/kitty/)
[![Multiplexer: Tmux](https://img.shields.io/badge/Tmux-Optional-1bb91f.svg?style=flat-square&logo=tmux&logoColor=white)](https://github.com/tmux/tmux)

</div>

<p align="center">
  <img src="assets/theme.png" alt="Theme Screenshot" width="49%" />
  <img src="assets/image.png" alt="Setup Screenshot" width="49%" />
</p>

> [!IMPORTANT]
> **Arch Linux Only:** `arch-shell` is strictly designed for **Arch Linux** (and Arch-based distributions using `pacman`). Non-Arch systems are detected and blocked automatically by `install.sh`.

---

## ✨ Stack Overview

| Component | Purpose | Managed Path |
| :--- | :--- | :--- |
| **Zsh** | Oh My Zsh, Powerlevel10k, autosuggestions, syntax highlighting, `lsd` | `~/.zshrc` |
| **Fish** | Catppuccin palette, Starship prompt, FZF bindings, helper functions | `~/.config/fish` |
| **Starship** | Minimal single-line prompt with language, Git, and runtime telemetry | `~/.config/starship.toml` |
| **Kitty** | Translucent, blurred terminal with JetBrainsMono Nerd Font & theme | `~/.config/kitty` |
| **Neovim** | LazyVim-based IDE configuration with LSP, Tailwind, and snippets | `~/.config/nvim` |
| **Fastfetch** | Compact Arch system banner on shell startup | `~/.config/fastfetch` |
| **Cava** | Terminal audio visualizer with custom shaders and themes | `~/.config/cava` |
| **Htop** | Pre-configured system resource monitor layout | `~/.config/htop` |
| **Tmux** *(optional)* | Catppuccin Mocha status bar, `Ctrl-a` prefix, vim navigation, `wl-copy` | `~/.config/tmux` |
| **syscheck** *(optional)* | Read-only Arch Linux system health, package, and security audit | `~/.zsh_syscheck` / `syscheck.fish` |

---

## 🚀 Quick Install

Run directly from GitHub Raw:

```bash
curl -fsSL https://raw.githubusercontent.com/sadid56/arch-shell/main/install.sh | bash
```

<details>
<summary>Alternative: Manual clone &amp; install</summary>

```bash
git clone https://github.com/sadid56/arch-shell.git ~/arch-shell
cd ~/arch-shell
./install.sh
```

</details>

### What `install.sh` Does

1. **Verifies Arch Linux** — Exits immediately if `/etc/arch-release` / `pacman` is missing.
2. **Clones or updates** `~/arch-shell` (if invoked via `curl | bash`).
3. **Interactive choices:**
   - Choose your primary shell: **Zsh** or **Fish**
   - Opt in to **`syscheck`** (Arch Linux health overview)
   - Opt in to **`tmux`** (terminal multiplexer config)
4. **Auto-installs missing packages** — Checks each dependency with `pacman -Qi`, installs only missing packages via `sudo pacman -Syu --needed --noconfirm`, and refreshes the font cache (`fc-cache -f`).
5. **Safely backs up existing configs** — Existing files/directories are moved to `*.backup` before symlinks are created (no silent overwrites).
6. **Sets default shell** — Updates your login shell with `chsh` if it differs from your selection.

> [!NOTE]
> After installation finishes, restart your terminal (or re-login) for the new shell and prompt to take effect. If you selected **Zsh**, Powerlevel10k will launch its first-time configuration wizard if `~/.p10k.zsh` does not already exist.

---

## 📦 Managed Packages (Auto-Installed)

No manual package installation is required—`install.sh` installs only what is missing:

| Scope | Arch Packages (`pacman`) |
| :--- | :--- |
| **Common** | `neovim`, `kitty`, `git`, `curl`, `wget`, `fzf`, `ripgrep`, `fd`, `unzip`, `gcc`, `lazygit`, `wl-clipboard`, `ttf-jetbrains-mono-nerd`, `nodejs`, `npm`, `fastfetch`, `cava`, `htop`, `zoxide` |
| **Zsh** | `zsh`, `lsd` |
| **Fish** | `fish`, `starship` |
| **syscheck** *(optional)* | `python`, `pacman-contrib` |
| **Tmux** *(optional)* | `tmux` |

---

## ⚡ Productivity Highlights

- **Shared Zsh & Fish Helpers:** `mkcd`, `extract` (`.tar.*`, `.zip`, `.rar`, `.7z`, etc.), `gi` (gitignore generator), `ports`, `myip`, `fcd` (fuzzy `cd`), `fkill` (fuzzy process killer), `fv` (fuzzy open in `nvim`), plus Git (`g`, `gs`, `ga`, `gc`, `gp`, `gl`, `gd`) and Docker (`d`, `dc`, `dps`) aliases.
- **Smart Navigation:** `zoxide` (`z <dir>`) and Catppuccin-styled `fzf` (`Ctrl+T`, `Ctrl+R`, `Alt+C`).
- **Tmux Keybinds** *(when enabled)*: Prefix `Ctrl-a`, split `|` / `-`, navigate `h/j/k/l`, copy in Vi mode (`v` then `y` to `wl-copy`), reload with `r`.
- **System Health Audit** *(when enabled)*:
  ```bash
  syscheck           # local hardware, storage, journal, package & security checks
  syscheck --online  # also check live updates, AUR/Flatpak, CVEs, mirror & Arch news
  syscheck --deep    # also verify all package-owned file paths on disk
  ```

---

## 🧹 Uninstall

> [!TIP]
> If you are currently inside a Zsh or Fish session, switch to Bash first (`exec bash`) before running the uninstaller.

Run directly from GitHub Raw:

```bash
curl -fsSL https://raw.githubusercontent.com/sadid56/arch-shell/main/uninstall.sh | bash
```

<details>
<summary>Alternative: Run locally from cloned repo</summary>

```bash
cd ~/arch-shell
./uninstall.sh
```

</details>

The uninstaller removes symlinks and optional `syscheck` helpers, restores any `*.backup` directories/files, optionally cleans up Oh My Zsh / Powerlevel10k, reverts your default shell to Bash, and optionally deletes `~/arch-shell`.
