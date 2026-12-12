"""Plot the two trajectories of E14 U. Requires Matplotlib only for the figure."""
import argparse
import gzip
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "v0_5/experiments/exp_003_yolk/results"


def draw(destination):
    with gzip.open(DATA / "traces/E14.json.gz") as stream:
        original = next(r for r in json.load(stream) if r["delay"] == 0 and r["arm"] == "U")
    with gzip.open(HERE / "evidence/continuations.json.gz") as stream:
        copied = next(b["run"] for b in json.load(stream) if b["run"]["case"] == "E14"
                      and b["run"]["arm"] == "U" and b["run"]["delay"] == 0)
    assert original["frames"][:26] == copied["frames"][:26]
    assert original["frames"][26]["issued"] != copied["frames"][26]["issued"]
    assert len(original["frames"]) == 398 and len(copied["frames"]) == 1024
    bg, ink, muted, grid = "#FBFAF5", "#16333A", "#48646B", "#D8E1DE"
    rust, green = "#BD4922", "#00796E"
    fig = plt.figure(figsize=(13, 5.65), facecolor=bg)
    fig.text(.037, .913, "One larva, two remembered locations", fontsize=23,
             weight="bold", color=ink)
    fig.text(.038, .847, "E14  /  U profile     •     After step 26, only the stored coordinates change.",
             color=muted, fontsize=13)
    fig.add_artist(Line2D([.038, .965], [.81, .81], transform=fig.transFigure, color=grid))
    ax = fig.add_axes([.025, .15, .4, .543], facecolor=bg)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(1.74, 7.92)
    ax.set_ylim(3.98, 8.32)
    fig.text(.038,.735,"Movement through step 36",fontsize=14,color=ink,weight="bold")
    for run, color in [(original,rust), (copied,green)]:
        path = [run["initial"]["pose"]] + [f["pose"] for f in run["frames"]]
        x, y, _ = zip(*path)
        ax.plot(x[:27],y[:27],lw=2.45,color=ink,solid_capstyle="round")
        ax.plot(x[26:37],y[26:37],lw=3,color=color,solid_capstyle="round")
        ax.scatter(x[27:37],y[27:37],s=11,color=color)
        ax.annotate("",xy=(x[36],y[36]),xytext=(x[35],y[35]),
                    arrowprops=dict(arrowstyle="-|>",lw=2.2,color=color,mutation_scale=15,shrinkB=0))
    for j in (0,13,26):
        ax.scatter(x[j],y[j],s=76,edgecolors=bg,lw=1.5,color=ink,zorder=5)
    ax.text(2.03,5.04,"Start",size=11,color=muted)
    ax.text(4.79,4.05,"Catch at 13",ha="center",size=11,color=ink,weight="bold")
    ax.annotate("Catch at 26",xy=(x[26]-.07,y[26]),xytext=(3.03,6.65),size=11,weight="bold",
                color=ink,arrowprops=dict(arrowstyle="-",color=muted,lw=.9))
    ax.text(4.84,7.98,"+20°",size=12,color=rust,weight="bold")
    ax.text(6.8,7.49,"−20°",size=12,color=green,weight="bold")
    fig.add_artist(Line2D([.431,.431],[.17,.756],transform=fig.transFigure,color=grid))
    fig.text(.469,.735,"Usable energy through step 1,024",fontsize=14,color=ink,weight="bold")
    a=fig.add_axes([.506,.232,.452,.412],facecolor=bg)
    for run, color in [(copied,green),(original,rust)]:
        energy = [run["initial"]["energy"]] + [f["energy"] for f in run["frames"]]
        a.plot(range(len(energy)),energy,color=color,lw=1.65)
        a.scatter(len(energy)-1,energy[-1],s=48,zorder=3,color=color,edgecolors=bg)
    for edge in a.spines.values():
        edge.set_visible(False)
    a.set_xlim(-5,1040)
    a.set_ylim(-.04,1.06)
    a.set_xticks([0,200,398,600,800,1024],["0","200","398","600","800","1,024"])
    a.set_yticks([0,.5,1],["0","0.5","1"])
    a.tick_params(length=0,pad=5,labelsize=10,colors=muted)
    a.grid(axis="y",c=grid,lw=.95)
    a.set_axisbelow(True)
    a.text(429,.056,"Exhausted at 398",color=rust,size=11,weight="bold")
    a.text(1004,.55,"Alive at 1,024",ha="right",color=green,size=11,weight="bold")
    for xx,color,label in [(.039,ink,"Shared path"),(.260,rust,"Original  ·  place from step 26"),
                           (.607,green,"Intervention  ·  place from step 13")]:
        fig.add_artist(Line2D([xx,xx+.023],[.077,.077],lw=3,transform=fig.transFigure,color=color))
        fig.text(xx+.034,.065,label,fontsize=11.3,color=color,weight="bold")
    fig.savefig(destination,dpi=150,facecolor=bg)
    plt.close(fig)


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("png",type=Path)
    draw(parser.parse_args().png)
