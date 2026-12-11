#!/usr/bin/env python3
#
# Universal Game Launcher
# Version 1.9.6 beta
#
# Copyright (C) 2026
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.
#
import gi, os, json, subprocess, shlex, uuid, shutil
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, Gio, GLib, GdkPixbuf

APP_DIR=os.path.expanduser("~/.config/ugl")
DATA_FILE=os.path.join(APP_DIR,"games.json")
os.makedirs(APP_DIR, exist_ok=True)

DEFAULT_CMD='sh -c "cd ~/.wine/drive_c/GAMEFOLDER && wine GAME.exe"'

# Terminal emulators supported for "Debug mode": (executable, arguments placed before the command)
TERMINALS=[
    ("gnome-terminal",["--"]),
    ("konsole",["-e"]),
    ("xfce4-terminal",["-x"]),
    ("mate-terminal",["-x"]),
    ("lxterminal",["-e"]),
    ("terminator",["-x"]),
    ("kitty",[]),
    ("alacritty",["-e"]),
    ("xterm",["-e"]),
    ("x-terminal-emulator",["-e"]),
]

def terminal_command(cmd, prefix=""):
    """Build the argv that runs `cmd` inside the first available terminal emulator."""
    script=""
    if prefix: script+="export WINEPREFIX=%s\n" % shlex.quote(os.path.expanduser(prefix))
    script+=cmd+'\nstatus=$?\necho\necho "[Process exited with code $status]"\nread -n 1 -s -r -p "Press any key to close..."'
    for exe,args in TERMINALS:
        path=shutil.which(exe)
        if path: return [path]+args+["bash","-c",script]
    return None

def load_games():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f: return json.load(f)
    except Exception: return []

def save_games(games):
    with open(DATA_FILE,"w",encoding="utf-8") as f: json.dump(games,f,indent=2,ensure_ascii=False)

# Application options (Tools > Options)
SETTINGS_FILE=os.path.join(APP_DIR,"settings.json")
ZOOM_LEVELS=["75%","100%","125%"]
ZOOM_NAMES={"75%":"small","100%":"medium","125%":"large"}
DEFAULT_SETTINGS={"zoom":"75%","command":DEFAULT_CMD,"prefix":"~/.wine"}

def load_settings():
    s=dict(DEFAULT_SETTINGS)
    try:
        with open(SETTINGS_FILE,"r",encoding="utf-8") as f: data=json.load(f)
        if isinstance(data,dict):
            s.update({k:v for k,v in data.items() if k in DEFAULT_SETTINGS and isinstance(v,str) and v.strip()})
    except Exception: pass
    if s["zoom"] not in ZOOM_LEVELS: s["zoom"]=DEFAULT_SETTINGS["zoom"]
    return s

def save_settings(settings):
    with open(SETTINGS_FILE,"w",encoding="utf-8") as f: json.dump(settings,f,indent=2,ensure_ascii=False)

class GameDialog(Gtk.Dialog):
    def __init__(self,parent,game=None):
        super().__init__(title="Game", transient_for=parent, flags=0)
        self.add_buttons(Gtk.STOCK_CANCEL,Gtk.ResponseType.CANCEL,Gtk.STOCK_OK,Gtk.ResponseType.OK)
        box=self.get_content_area(); grid=Gtk.Grid(column_spacing=8,row_spacing=8,margin=12); box.add(grid)
        self.entries={}
        fields=[("name","Name"),("type","Type"),("cover","Cover image"),("command","Command"),("prefix","Wine prefix"),("comment","Comment")]
        for i,(key,label) in enumerate(fields):
            grid.attach(Gtk.Label(label=label,xalign=0),0,i,1,1)
            if key == "cover":
                row=Gtk.Box(spacing=6)
                e=Gtk.Entry(); e.set_hexpand(True)
                row.pack_start(e,True,True,0)
                browse=Gtk.Button(label="Browse…")
                browse.set_tooltip_text("Choose a cover image")
                browse.connect("clicked", self.choose_cover, e)
                row.pack_start(browse,False,False,0)
                grid.attach(row,1,i,1,1)
            elif key == "command":
                row=Gtk.Box(spacing=6)
                e=Gtk.Entry(); e.set_hexpand(True)
                row.pack_start(e,True,True,0)
                browse=Gtk.Button(label="Browse…")
                browse.set_tooltip_text("Select the game's executable file")
                browse.connect("clicked", self.choose_executable, e)
                row.pack_start(browse,False,False,0)
                grid.attach(row,1,i,1,1)
            else:
                e=Gtk.Entry(); e.set_hexpand(True); grid.attach(e,1,i,1,1)
            self.entries[key]=e
        grid.attach(Gtk.Label(label="Debug mode",xalign=0),0,len(fields),1,1)
        self.debug_check=Gtk.CheckButton(label="Run in a terminal emulator")
        self.debug_check.set_tooltip_text("Run the command in a terminal window to see its output")
        grid.attach(self.debug_check,1,len(fields),1,1)
        if game:
            for k,e in self.entries.items(): e.set_text(game.get(k,""))
            self.debug_check.set_active(bool(game.get("debug",False)))
        else:
            s=getattr(parent,"settings",DEFAULT_SETTINGS)
            self.entries["command"].set_text(s["command"])
            self.entries["prefix"].set_text(os.path.expanduser(s["prefix"]))
        self.show_all()
    def choose_cover(self, button, entry):
        dialog=Gtk.FileChooserDialog(
            title="Select a cover image",
            parent=self,
            action=Gtk.FileChooserAction.OPEN,
            buttons=(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        )
        dialog.set_local_only(True)
        filt=Gtk.FileFilter(); filt.set_name("Images"); filt.add_mime_type("image/png"); filt.add_mime_type("image/jpeg"); filt.add_mime_type("image/webp"); filt.add_mime_type("image/gif"); filt.add_pattern("*.jpg"); filt.add_pattern("*.jpeg"); filt.add_pattern("*.png"); filt.add_pattern("*.webp"); filt.add_pattern("*.gif")
        dialog.add_filter(filt)
        allf=Gtk.FileFilter(); allf.set_name("All files"); allf.add_pattern("*"); dialog.add_filter(allf)
        if entry.get_text().strip():
            try: dialog.set_filename(os.path.expanduser(entry.get_text().strip()))
            except Exception: pass
        if dialog.run() == Gtk.ResponseType.OK:
            entry.set_text(dialog.get_filename())
        dialog.destroy()
    def choose_executable(self, button, entry):
        dialog=Gtk.FileChooserDialog(
            title="Select the game's executable file",
            parent=self,
            action=Gtk.FileChooserAction.OPEN,
            buttons=(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        )
        dialog.set_local_only(True)
        if dialog.run() == Gtk.ResponseType.OK:
            path=dialog.get_filename()
            directory=os.path.dirname(path) or "."
            filename=os.path.basename(path)
            entry.set_text('sh -c "cd %s && wine %s"' % (shlex.quote(directory), shlex.quote(filename)))
        dialog.destroy()

    def get_game(self):
        g={k:e.get_text().strip() for k,e in self.entries.items()}
        g["debug"]=self.debug_check.get_active()
        return g

# Options
class OptionsDialog(Gtk.Dialog):
    def __init__(self,parent,settings):
        super().__init__(title="Options",transient_for=parent,flags=0)
        self.add_buttons(Gtk.STOCK_CANCEL,Gtk.ResponseType.CANCEL,Gtk.STOCK_OK,Gtk.ResponseType.OK)
        box=self.get_content_area(); grid=Gtk.Grid(column_spacing=8,row_spacing=8,margin=12); box.add(grid)

        grid.attach(Gtk.Label(label="Default cover zoom",xalign=0),0,0,1,1)
        self.zoom_combo=Gtk.ComboBoxText()
        for z in ZOOM_LEVELS: self.zoom_combo.append_text(z)
        self.zoom_combo.set_active(ZOOM_LEVELS.index(settings.get("zoom",DEFAULT_SETTINGS["zoom"])))
        self.zoom_combo.set_tooltip_text("Cover size used when the launcher starts")
        grid.attach(self.zoom_combo,1,0,1,1)

        grid.attach(Gtk.Label(label="Default launch command",xalign=0),0,1,1,1)
        self.cmd_entry=Gtk.Entry(); self.cmd_entry.set_hexpand(True); self.cmd_entry.set_width_chars(50)
        self.cmd_entry.set_text(settings.get("command",DEFAULT_SETTINGS["command"]))
        self.cmd_entry.set_tooltip_text("Pre-filled when adding a game, and used for games that have no command")
        grid.attach(self.cmd_entry,1,1,1,1)

        grid.attach(Gtk.Label(label="Default Wine prefix",xalign=0),0,2,1,1)
        row=Gtk.Box(spacing=6)
        self.prefix_entry=Gtk.Entry(); self.prefix_entry.set_hexpand(True)
        self.prefix_entry.set_text(settings.get("prefix",DEFAULT_SETTINGS["prefix"]))
        self.prefix_entry.set_tooltip_text("Pre-filled when adding a game, and used for games that have no Wine prefix")
        row.pack_start(self.prefix_entry,True,True,0)
        browse=Gtk.Button(label="Browse…")
        browse.set_tooltip_text("Choose the default Wine prefix folder")
        browse.connect("clicked",self.choose_prefix)
        row.pack_start(browse,False,False,0)
        grid.attach(row,1,2,1,1)

        hint=Gtk.Label(xalign=0)
        hint.set_markup("<small>These defaults apply to new games and to games with an empty command or prefix.</small>")
        grid.attach(hint,0,3,2,1)
        self.show_all()
    def choose_prefix(self,button):
        dialog=Gtk.FileChooserDialog(
            title="Select the default Wine prefix",
            parent=self,
            action=Gtk.FileChooserAction.SELECT_FOLDER,
            buttons=(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        )
        dialog.set_local_only(True)
        current=os.path.expanduser(self.prefix_entry.get_text().strip())
        if current and os.path.isdir(current): dialog.set_filename(current)
        if dialog.run() == Gtk.ResponseType.OK:
            self.prefix_entry.set_text(dialog.get_filename())
        dialog.destroy()
    def get_settings(self):
        return {
            "zoom":self.zoom_combo.get_active_text() or DEFAULT_SETTINGS["zoom"],
            "command":self.cmd_entry.get_text().strip() or DEFAULT_SETTINGS["command"],
            "prefix":self.prefix_entry.get_text().strip() or DEFAULT_SETTINGS["prefix"],
        }

# Tools
class SettingsDialog(Gtk.Dialog):
    def __init__(self,parent):
        super().__init__(title="Tools",transient_for=parent,flags=0)
        self.main_window=parent
        box=self.get_content_area(); box.set_margin_top(12); box.set_margin_bottom(12)
        tools=[("Wine cfg","winecfg"),("Wine Tricks","winetricks"),("Wine Uninstaller","wine uninstaller"),("Registry","wine regedit"),("File Explorer","wine explorer"),("Task Manager","wine taskmgr"),("Screen Recorder","simplescreenrecorder --logfile")]
        for label,cmd in tools:
            b=Gtk.Button(label=label); b.set_margin_start(12); b.set_margin_end(12); b.connect("clicked",self.run_tool,cmd); box.pack_start(b,False,False,3)
        box.pack_start(Gtk.Separator(),False,False,6)
        opt=Gtk.Button(label="Options"); opt.set_margin_start(12); opt.set_margin_end(12); opt.connect("clicked",self.open_options); box.pack_start(opt,False,False,3)
        self.show_all()
    def run_tool(self,button,cmd):
        try: subprocess.Popen(shlex.split(cmd), start_new_session=True)
        except Exception as e: self.parent_message(str(e))
    def open_options(self,button):
        self.main_window.open_options(self)
    def parent_message(self,msg): pass

class MainWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Universal Game Launcher",default_width=900,default_height=600)
        self.games=load_games(); self.sort_key="name"; self.view_mode="grid"
        self.settings=load_settings(); self.zoom=ZOOM_NAMES[self.settings["zoom"]]
        self.connect("destroy",Gtk.main_quit)
        root=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6); self.add(root)
        toolbar=Gtk.Box(spacing=6); toolbar.set_margin_start(8); toolbar.set_margin_end(8)
        root.pack_start(toolbar,False,False,6)
        add=Gtk.Button(label="＋ Add"); add.connect("clicked",self.add_game); toolbar.pack_start(add,False,False,0)
        edit=Gtk.Button(label="Modify"); edit.connect("clicked",self.edit_game); toolbar.pack_start(edit,False,False,0)
        delete=Gtk.Button(label="Remove"); delete.connect("clicked",self.delete_game); toolbar.pack_start(delete,False,False,0)
        wine=Gtk.Button(); wine.set_image(Gtk.Image.new_from_icon_name("preferences-system" if Gtk.IconTheme.get_default().has_icon("preferences-system") else "emblem-system",Gtk.IconSize.BUTTON)); wine.set_tooltip_text("Tools"); wine.connect("clicked",lambda *_:SettingsDialog(self).run()); toolbar.pack_end(wine,False,False,0)
        self.view_list=Gtk.Button(); self.view_list.set_image(Gtk.Image.new_from_icon_name("view-list",Gtk.IconSize.BUTTON)); self.view_list.set_tooltip_text("List view"); self.view_list.connect("clicked",lambda *_:self.set_view("list")); toolbar.pack_end(self.view_list,False,False,0)
        self.view_grid=Gtk.Button(); self.view_grid.set_image(Gtk.Image.new_from_icon_name("view-grid",Gtk.IconSize.BUTTON)); self.view_grid.set_tooltip_text("Grid view"); self.view_grid.connect("clicked",lambda *_:self.set_view("grid")); toolbar.pack_end(self.view_grid,False,False,0)
        self.zoom_combo=Gtk.ComboBoxText()
        for x in ["75%","100%","125%"]: self.zoom_combo.append_text(x)
        self.zoom_combo.set_active(ZOOM_LEVELS.index(self.settings["zoom"])); self.zoom_combo.set_tooltip_text("Item size"); self.zoom_combo.connect("changed",self.change_zoom); toolbar.pack_end(self.zoom_combo,False,False,0)
        self.search=Gtk.SearchEntry(); self.search.set_placeholder_text("Search…"); self.search.connect("search-changed",lambda *_:self.refresh()); toolbar.pack_end(self.search,False,False,0)
        self.combo=Gtk.ComboBoxText()
        self.combo.append_text("A–Z")
        self.combo.append_text("Type")
        self.combo.append_text("Date")
        self.combo.set_active(0); self.combo.set_tooltip_text("Sort games"); self.combo.connect("changed",self.change_sort); toolbar.pack_end(self.combo,False,False,0)
        self.list=Gtk.ListBox(); self.list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.grid=Gtk.FlowBox(); self.grid.set_selection_mode(Gtk.SelectionMode.SINGLE); self.grid.set_max_children_per_line(6); self.grid.set_min_children_per_line(1); self.grid.set_row_spacing(4); self.grid.set_column_spacing(4); self.grid.set_margin_top(4); self.grid.set_margin_bottom(4); self.grid.set_margin_start(4); self.grid.set_margin_end(4)
        css=Gtk.CssProvider()
        css.load_from_data(b"""
        flowboxchild {
            padding: 5px 0px;
            margin: 0px;
        }
        flowboxchild:selected {
            outline-offset: 0px;
        }
        """)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        self.stack=Gtk.Stack(); self.stack.add_named(self.list,"list"); self.stack.add_named(self.grid,"grid")
        scroll=Gtk.ScrolledWindow(); scroll.add(self.stack); root.pack_start(scroll,True,True,0)
        self.refresh(); self.show_all()
    def change_sort(self,c):
        self.sort_key={"A–Z":"name","Type":"type","Date":"id"}[c.get_active_text()]; self.refresh()
    def set_view(self, mode):
        self.view_mode=mode; self.stack.set_visible_child_name(mode); self.refresh()
    def change_zoom(self, combo):
        self.zoom=ZOOM_NAMES[combo.get_active_text()]
        self.refresh()
    def open_options(self, parent=None):
        d=OptionsDialog(parent or self,self.settings)
        if d.run()==Gtk.ResponseType.OK:
            self.settings=d.get_settings()
            try: save_settings(self.settings)
            except Exception as e:
                md=Gtk.MessageDialog(d,0,Gtk.MessageType.ERROR,Gtk.ButtonsType.OK,str(e)); md.run(); md.destroy()
            # Apply the chosen zoom right away (triggers a refresh if it changed)
            self.zoom_combo.set_active(ZOOM_LEVELS.index(self.settings["zoom"]))
        d.destroy()
    def sizes(self):
        return {"small":(90,130),"medium":(120,175),"large":(160,230)}[self.zoom]
    def load_cover(self, path, size):
        try:
            pb=GdkPixbuf.Pixbuf.new_from_file(os.path.expanduser(path))
            w,h=pb.get_width(),pb.get_height()
            scale=min(float(size)/w, float(size)/h)
            nw=max(1,int(w*scale)); nh=max(1,int(h*scale))
            return pb.scale_simple(nw,nh,GdkPixbuf.InterpType.BILINEAR)
        except Exception:
            return None
    def grid_title(self, name):
        name = name or "Untitled"
        return "\n".join(name[i:i+20] for i in range(0, len(name), 20))

    def selected(self):
        row = self.list.get_selected_row() if self.view_mode == "list" else self.grid.get_selected_children()[0] if self.grid.get_selected_children() else None
        return row.game if row else None
    def refresh(self):
        for r in self.list.get_children(): self.list.remove(r)
        for r in self.grid.get_children(): self.grid.remove(r)
        list_px, grid_px = self.sizes()
        q=self.search.get_text().lower()
        games=[g for g in self.games if q in g.get("name","").lower() or q in g.get("type","").lower()]
        games.sort(key=lambda g:g.get(self.sort_key,"").lower() if isinstance(g.get(self.sort_key,""),str) else g.get(self.sort_key,0))
        for g in games:
            if self.view_mode == "list":
                row=Gtk.ListBoxRow(); row.game=g
                h=Gtk.Box(spacing=12,margin=8)
                cover_w, cover_h = list_px, int(list_px * 1.45)
                frame=Gtk.Alignment.new(0.5,0.5,0,0)
                frame.set_size_request(cover_w, cover_h)
                img=Gtk.Image()
                if g.get("cover") and os.path.exists(os.path.expanduser(g["cover"])):
                    pb=GdkPixbuf.Pixbuf.new_from_file(os.path.expanduser(g["cover"]))
                    scale=min(float(cover_w)/pb.get_width(), float(cover_h)/pb.get_height())
                    nw=max(1,int(pb.get_width()*scale)); nh=max(1,int(pb.get_height()*scale))
                    frame.add(Gtk.Image.new_from_pixbuf(pb.scale_simple(nw,nh,GdkPixbuf.InterpType.BILINEAR)))
                else:
                    img.set_from_icon_name("applications-games",Gtk.IconSize.DIALOG)
                    frame.add(img)
                h.pack_start(frame,False,False,0)

                info=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4)
                info.set_valign(Gtk.Align.FILL)
                info.set_size_request(0,cover_h)
                info.pack_start(Gtk.Label(label=g.get("name","Untitled"),xalign=0),False,False,0)
                info.pack_start(Gtk.Label(label=g.get("type",""),xalign=0),False,False,0)

                desc=Gtk.Label(label=g.get("comment",""),xalign=0)
                desc.set_line_wrap(True)
                desc.set_max_width_chars(60)
                desc.set_valign(Gtk.Align.START)
                info.pack_start(desc,True,True,0)
                h.pack_start(info,True,True,8)

                run_area=Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                run_area.set_size_request(110,cover_h)
                run_area.set_valign(Gtk.Align.FILL)

                b=Gtk.Button(label="Run")
                b.connect("clicked",self.launch,g)
                b.set_halign(Gtk.Align.CENTER)
                b.set_valign(Gtk.Align.CENTER)
                run_area.pack_start(b,True,True,0)

                separator=Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
                h.pack_start(separator,False,False,8)
                h.pack_start(run_area,False,False,0)

                row.add(h); self.list.add(row)
            else:
                child=Gtk.FlowBoxChild(); child.game=g
                child.set_halign(Gtk.Align.FILL)
                child.set_valign(Gtk.Align.START)
                child.set_margin_top(0); child.set_margin_bottom(0)
                child.set_margin_start(0); child.set_margin_end(0)
                box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=5)
                box.set_halign(Gtk.Align.CENTER)
                box.set_valign(Gtk.Align.START)
                img=Gtk.Image()
                cover_path=os.path.expanduser(g.get("cover","")) if g.get("cover") else ""
                if cover_path and os.path.exists(cover_path):
                    pb=GdkPixbuf.Pixbuf.new_from_file(cover_path)
                    box_w, box_h = grid_px, int(grid_px * 1.45)
                    scale=min(float(box_w)/pb.get_width(), float(box_h)/pb.get_height())
                    nw=max(1,int(pb.get_width()*scale)); nh=max(1,int(pb.get_height()*scale))
                    scaled=pb.scale_simple(nw,nh,GdkPixbuf.InterpType.BILINEAR)
                    frame=Gtk.Alignment.new(0.5,0.5,0,0)
                    frame.set_size_request(box_w, box_h)
                    frame.add(Gtk.Image.new_from_pixbuf(scaled))
                    box.pack_start(frame,False,False,0)
                    child.set_size_request(box_w+8,-1)
                else:
                    box_w, box_h = grid_px, int(grid_px * 1.45)
                    frame=Gtk.Alignment.new(0.5,0.5,0,0)
                    frame.set_size_request(box_w, box_h)
                    img.set_from_icon_name("applications-games",Gtk.IconSize.DIALOG)
                    frame.add(img)
                    box.pack_start(frame,False,False,0)
                    child.set_size_request(box_w+8,-1)
                title=Gtk.Label(label=self.grid_title(g.get("name","Untitled")),xalign=0.5)
                title.set_line_wrap(False)
                title.set_justify(Gtk.Justification.CENTER)
                title.set_max_width_chars(20)
                title.set_width_chars(20)
                box.pack_start(title,False,False,0)
                b=Gtk.Button(label="Run"); b.connect("clicked",self.launch,g); box.pack_start(b,False,False,0); child.add(box); self.grid.add(child)
        self.list.show_all(); self.grid.show_all(); self.stack.set_visible_child_name(self.view_mode)
    def add_game(self,*_):
        d=GameDialog(self); r=d.run()
        if r==Gtk.ResponseType.OK:
            g=d.get_game(); g["id"]=len(self.games)+1; self.games.append(g); save_games(self.games); self.refresh()
        d.destroy()
    def edit_game(self,*_):
        g=self.selected()
        if not g:return
        d=GameDialog(self,g); r=d.run()
        if r==Gtk.ResponseType.OK: g.update(d.get_game()); save_games(self.games); self.refresh()
        d.destroy()
    def delete_game(self,*_):
        g=self.selected()
        if not g:
            return
        md=Gtk.MessageDialog(self,0,Gtk.MessageType.WARNING,Gtk.ButtonsType.NONE,
                             "Remove game?")
        md.format_secondary_text('Are you sure you want to remove "%s"?' % g.get("name","Untitled"))
        md.add_button(Gtk.STOCK_CANCEL,Gtk.ResponseType.CANCEL)
        md.add_button(Gtk.STOCK_REMOVE,Gtk.ResponseType.OK)
        response=md.run()
        md.destroy()
        if response == Gtk.ResponseType.OK:
            self.games.remove(g)
            save_games(self.games)
            self.refresh()
    def launch(self,button,g):
        cmd=g.get("command") or self.settings["command"]
        prefix=g.get("prefix") or self.settings["prefix"]
        env=os.environ.copy()
        if prefix: env["WINEPREFIX"]=os.path.expanduser(prefix)
        try:
            if g.get("debug"):
                argv=terminal_command(cmd,prefix)
                if not argv: raise RuntimeError("No supported terminal emulator found (tried: %s)." % ", ".join(t[0] for t in TERMINALS))
                subprocess.Popen(argv,env=env,start_new_session=True)
            else:
                subprocess.Popen(cmd,shell=True,env=env,start_new_session=True)
        except Exception as e:
            md=Gtk.MessageDialog(self,0,Gtk.MessageType.ERROR,Gtk.ButtonsType.OK,str(e)); md.run(); md.destroy()

if __name__=="__main__": MainWindow(); Gtk.main()
