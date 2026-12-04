"""Embedded abstract canvas on the existing local connection."""
import tkinter as tk
from tkinter import ttk
from scene_state import WIDTH, HEIGHT, interpolate
from map_state import MAPS
from session_state import THEMES

COLORS = ("#79bdc7","#dfb676","#a9c49b","#bb9bdb")

class CanvasPanel:
    def __init__(self,parent,send):
        self.parent,self.send=parent,send
        self.label=tk.StringVar()
        ttk.Label(parent,textvariable=self.label).pack(anchor="w",pady=6)
        self.canvas=tk.Canvas(parent,width=WIDTH,height=HEIGHT,bg="#17201e",highlightthickness=0)
        self.canvas.pack(padx=4,pady=4)
        ttk.Label(parent,text="Click the canvas and use arrow keys to move your abstract marker.").pack(pady=5)
        self.keys=set()
        self.canvas.bind("<Button-1>",lambda e:self.canvas.focus_set())
        self.canvas.bind("<KeyPress>",lambda e:self.keys.add(e.keysym))
        self.canvas.bind("<KeyRelease>",lambda e:self.keys.discard(e.keysym))
        self.canvas.bind("<FocusOut>",lambda e:self.keys.clear())
        self.canvas.bind("<Unmap>",lambda e:self.keys.clear())
        self.reset()
        parent.after(33,self.render)
        parent.after(100,self.move)

    def reset(self):
        self.ident=None
        self.map_id,self.theme="grid","forest"
        self.generation,self.revision,self.seq=0,-1,0
        self.pending=None
        self.markers,self.positions={},{}
        self.keys.clear()
        self.label.set("Connect to a local session.")

    def lobby(self,event):
        state,info=event["session"],event["map"]
        if (self.map_id,self.generation)!=(info["current"],info["generation"]):
            self.positions.clear()
            self.markers.clear()
        self.map_id,self.generation=info["current"],info["generation"]
        self.theme,self.pending=state["theme"],info["pending"]
        self.label.set("Waiting for layout confirmations…" if self.pending else MAPS[self.map_id]["title"])

    def snapshot(self,event):
        if event["revision"]<=self.revision or event["map_generation"]!=self.generation or event["map_id"]!=self.map_id:
            return
        self.revision=event["revision"]
        self.markers={m["id"]:m for m in event["markers"]}
        self.positions={i:p for i,p in self.positions.items() if i in self.markers}
        if self.ident in self.markers:
            self.seq=max(self.seq,self.markers[self.ident]["seq"])

    def move(self):
        if self.ident is not None and not self.pending and self.canvas.focus_get()==self.canvas and self.canvas.winfo_ismapped():
            dx=int("Right" in self.keys)-int("Left" in self.keys)
            dy=int("Down" in self.keys)-int("Up" in self.keys)
            if dx or dy:
                self.seq+=1
                self.send({"type":"marker_move","dx":dx,"dy":dy,"seq":self.seq,"map_generation":self.generation})
        self.parent.after(100,self.move)

    def render(self):
        if self.canvas.winfo_ismapped():
            self.canvas.delete("all")
            bg,grid=THEMES[self.theme]
            self.canvas.configure(bg=bg)
            for x in range(0,WIDTH,40):
                self.canvas.create_line(x,0,x,HEIGHT,fill=grid)
            for y in range(0,HEIGHT,40):
                self.canvas.create_line(0,y,WIDTH,y,fill=grid)
            for x,y,r in MAPS[self.map_id]["objects"]:
                self.canvas.create_oval(x-r,y-r,x+r,y+r,outline="#a9c49b",width=2)
            for i,m in self.markers.items():
                x,y=self.positions.get(i,(m["x"],m["y"]))
                x,y=interpolate(x,m["x"],.25),interpolate(y,m["y"],.25)
                self.positions[i]=(x,y)
                self.canvas.create_oval(x-10,y-10,x+10,y+10,fill=COLORS[(i-1)%4],outline="")
                self.canvas.create_text(x,y-20,text=m["name"]+(" (you)" if i==self.ident else ""),fill="white")
        self.parent.after(33,self.render)
