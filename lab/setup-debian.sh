#!/usr/bin/env bash
set -euo pipefail

if ! grep -qx 'ID=debian' /etc/os-release 2>/dev/null; then
    printf 'Run this script inside the Debian VM.\n' >&2
    exit 1
fi

if (( EUID == 0 )) || ! command -v sudo >/dev/null; then
    printf 'Run this script as your normal user with sudo access, not as root.\n' >&2
    exit 1
fi

sudo apt update
sudo apt install -y \
    zsh zsh-autosuggestions zsh-syntax-highlighting nmap tmux bat \
    ca-certificates curl git perl libnet-ssleay-perl libio-socket-ssl-perl \
    libxml-writer-perl libxml-libxml-perl

# Do not mix Debian/alternative Docker packages with Docker's official packages.
# Stop rather than removing packages (and potentially disrupting workloads).
conflicts=()
for package in docker.io docker-compose docker-doc podman-docker containerd runc; do
    if [[ "$(dpkg-query -W -f='${Status}' "$package" 2>/dev/null || true)" == 'install ok installed' ]]; then
        conflicts+=("$package")
    fi
done
if (( ${#conflicts[@]} )); then
    printf 'Conflicting packages installed: %s\n' "${conflicts[*]}" >&2
    printf 'Review and remove them manually before rerunning this script.\n' >&2
    exit 1
fi

# Use Docker's official Debian repository for Engine and the Compose plugin.
# shellcheck source=/dev/null
. /etc/os-release
if [[ -z "${VERSION_CODENAME:-}" ]]; then
    printf 'Cannot determine the Debian release codename.\n' >&2
    exit 1
fi
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/debian/gpg \
    -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources > /dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/debian
Suites: $VERSION_CODENAME
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF

sudo apt update
sudo apt install -y \
    docker-ce docker-ce-cli containerd.io \
    docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker

# Docker group membership grants root-equivalent privileges.
sudo usermod -aG docker "$(id -un)"

sudo docker version
sudo docker compose version

bin_dir="$HOME/.local/bin"
nikto_version=2.6.1
nikto_dir="$HOME/.local/share/nikto-$nikto_version"
mkdir -p "$bin_dir" "$(dirname "$nikto_dir")"

# Debian packages Nikto in non-free. Use a fixed upstream release without
# changing the VM's APT sources.
if [[ ! -e "$nikto_dir" && ! -L "$nikto_dir" ]]; then
    git clone --depth 1 --branch "$nikto_version" \
        https://github.com/sullo/nikto.git "$nikto_dir"
fi

ensure_link() {
    local target=$1 link=$2
    if [[ ! -x "$target" ]]; then
        printf 'Expected an executable at %s\n' "$target" >&2
        return 1
    fi
    if [[ -L "$link" && "$(readlink "$link")" == "$target" ]]; then
        return
    fi
    # Do not overwrite an existing file or follow a symlink to a directory.
    ln -sT -- "$target" "$link"
}

ensure_link /usr/bin/batcat "$bin_dir/bat"
ensure_link "$nikto_dir/program/nikto.pl" "$bin_dir/nikto"

# Install without running the upstream installer or replacing the user's zshrc.
omz_dir="$HOME/.oh-my-zsh"
if [[ ! -e "$omz_dir" && ! -L "$omz_dir" ]]; then
    git clone --depth 1 https://github.com/ohmyzsh/ohmyzsh.git "$omz_dir"
fi
if [[ ! -r "$omz_dir/oh-my-zsh.sh" ]]; then
    printf 'Expected Oh My Zsh at %s\n' "$omz_dir" >&2
    exit 1
fi

zshrc="${ZDOTDIR:-$HOME}/.zshrc"
mkdir -p "$(dirname "$zshrc")"
zshrc_tmp="$(mktemp)"
trap 'rm -f "$zshrc_tmp"' EXIT
# Replace only our managed blocks, including the old standalone prompt.
if [[ -f "$zshrc" ]]; then
    perl -0pe 's/^# BEGIN SOR2 Debian setup\n.*?^# END SOR2 Debian setup\n?//msg; s/^# BEGIN SOR2 Zsh prompt\n.*?^# END SOR2 Zsh prompt\n?//msg; s/\s*\z/\n/' \
        "$zshrc" > "$zshrc_tmp"
fi
cat >> "$zshrc_tmp" <<'ZSHRC'

# BEGIN SOR2 Debian setup
[[ ":$PATH:" == *":$HOME/.local/bin:"* ]] || export PATH="$HOME/.local/bin:$PATH"

export ZSH="$HOME/.oh-my-zsh"
ZSH_THEME="robbyrussell"
plugins=(git)
zstyle ':omz:update' mode disabled
source "$ZSH/oh-my-zsh.sh"

zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Za-z}'

if [[ -z ${HISTFILE:-} ]]; then
    HISTFILE="$HOME/.zsh_history"
    HISTSIZE=5000
    SAVEHIST=5000
    setopt append_history
fi

source /usr/share/zsh-autosuggestions/zsh-autosuggestions.zsh
# Load highlighting after completion and autosuggestions.
source /usr/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
# END SOR2 Debian setup
ZSHRC
zsh -n "$zshrc_tmp"
if ! cmp -s "$zshrc_tmp" "$zshrc"; then
    if [[ -e "$zshrc" ]]; then
        backup="$(mktemp "${zshrc}.backup.XXXXXX")"
        cp -p "$zshrc" "$backup"
        printf 'Zsh configuration backup: %s\n' "$backup"
    fi
    cat "$zshrc_tmp" > "$zshrc"
fi

# Change the login shell persistently, not the shell running this script.
current_user="$(id -un)"
zsh_path="$(command -v zsh)"
login_shell="$(getent passwd "$current_user" | cut -d: -f7)"
if [[ "$login_shell" != "$zsh_path" ]]; then
    sudo chsh -s "$zsh_path" "$current_user"
fi

printf 'Setup complete. Zsh is configured as your default login shell.\n'
printf 'Log out and back in to start Zsh, or run "exec zsh" for this terminal.\n'
printf 'Your user was added to the docker group (root-equivalent privileges).\n'
printf 'Log out and back in to use "docker" and "docker compose" without sudo.\n'
