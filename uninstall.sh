#!/bin/sh
set -eu

APP_DIR="$HOME/.local/share/ugl"
BIN_FILE="$HOME/.local/share/ugl/ugl"
DESKTOP_FILE="$HOME/.local/share/applications/ugl.desktop"
ICON_FILE="$HOME/.local/share/icons/hicolor/256x256/apps/ugl_icon_256.png"
CONFIG_DIR="$HOME/.config/ugl"

printf '%s\n' '=== Uninstalling Universal Game Launcher ==='
printf '[1/3] Removing the launcher...\n'
rm -f "$BIN_FILE"

printf '[2/3] Deleting application files...\n'
rm -rf "$APP_DIR"
rm -f "$DESKTOP_FILE"
rm -f "$ICON_FILE"

printf '[3/3] User data...\n'
if [ -d "$CONFIG_DIR" ]; then
    printf 'Also delete the configured user games shortcuts ? [y/N] '
    read answer
    case "$answer" in
        y|Y|yes|Yes|YES)
            rm -rf "$CONFIG_DIR"
            printf '       User data deleted.\n'
            ;;
        *)
            printf '       User data preserved in %s\n' "$CONFIG_DIR"
            ;;
    esac
fi

printf '%s\n' 'Uninstallation complete.'
