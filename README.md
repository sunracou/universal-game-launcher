# Universal Game Launcher

A simple GTK3 launcher that lets you organize your Windows and Linux games into a graphical library and launch them using the corresponding Wine configurations.

# Copyright (C) 2026

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with this program. If not, see <https://www.gnu.org/licenses/>.

## Dependencies

```bash
sudo apt update
sudo apt install python3 python3-gi gir1.2-gtk-3.0
```

## Install

```bash
tar -xvf universal-game-launcher_linux_1.9.6-en.tar.gz
cd universal-game-launcher_linux_1.9.6-en
chmod +x install.sh
./install.sh
```

## Launch

```bash
~/.local/share/ugl/ugl
```

The data are saved in `~/.config/ugl/games.json`
The settings are stored in `~/.config/ugl/settings.json`


## Uninstall

```bash
tar -xvf universal-game-launcher_linux_1.9.6-en.tar.gz
cd universal-game-launcher_linux_1.9.6-en
chmod +x uninstall.sh
./uninstall.sh
```
