"""Render exploratory feeding graphs and temporal-order comparison."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch
from matplotlib.path import Path as MPath
import numpy as np

HERE = Path(__file__).resolve().parent
BLUE, ORANGE, GREEN, INK = '#2366a8', '#d07b20', '#32836b', '#192d40'
plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':11,
                     'svg.fonttype':'none', 'svg.hashsalt':'seed-feeding-graph-probe'})


def node(ax, xy, label, color, radius=.25):
    ax.add_patch(Circle(xy, radius, facecolor=color, edgecolor='white', lw=2, zorder=4))
    ax.text(*xy, label, ha='center', va='center', color='white', weight='bold', zorder=5)


def bipartite(ax, matrix, title, subtitle):
    ax.set_xlim(-.6,2.7);ax.set_ylim(-1.25,1.48);ax.axis('off')
    ax.set_title(title,loc='left',fontweight='bold',fontsize=13,pad=24)
    ax.text(0,1.035,subtitle,transform=ax.transAxes,color='#526577',fontsize=10)
    positions = [(0,.7),(0,-.7)]
    targets = [(2,.7),(2,-.7)]
    for i,start in enumerate(positions):
        for j,end in enumerate(targets):
            n=matrix[i][j]
            if not n:continue
            color=[BLUE,ORANGE][i]
            arrow=FancyArrowPatch(start,end,arrowstyle='-|>',mutation_scale=14,
                                  shrinkA=19,shrinkB=19,lw=1+.23*n,color=color,alpha=.8)
            ax.add_patch(arrow)
            fraction=.36 if i!=j else .53
            pos=np.array(start)+(np.array(end)-start)*fraction
            ax.text(*pos,str(n),ha='center',va='center',weight='bold',color=color,fontsize=13,
                    bbox=dict(boxstyle='round,pad=.14',facecolor='white',edgecolor='none'),zorder=6)
    for i,xy in enumerate(positions):node(ax,xy,f'O{i+1}',[BLUE,ORANGE][i])
    for j,xy in enumerate(targets):node(ax,xy,f'P{j}',GREEN)
    ax.text(0,-1.12,'Organisms',ha='center',fontsize=10,color='#526577')
    ax.text(2,-1.12,'Renewable prey slots',ha='center',fontsize=10,color='#526577')


def succession(ax,matrix):
    ax.set_title('3  Who captures next?',loc='left',fontweight='bold',fontsize=13,pad=24)
    ax.text(0,1.035,'C pooled across worlds · 273 ordered links',transform=ax.transAxes,color='#526577',fontsize=10)
    ax.set_xlim(-1.85,1.85);ax.set_ylim(-1.25,1.55);ax.axis('off')
    points=[(-.85,0),(.85,0)]
    for i in range(2):
        start,end=points[i],points[1-i]
        ax.add_patch(FancyArrowPatch(start,end,connectionstyle='arc3,rad=-.40',arrowstyle='-|>',
                                    shrinkA=22,shrinkB=22,mutation_scale=17,color=[BLUE,ORANGE][i],lw=3))
        ax.text(0,.5 if i==0 else -.5,str(matrix[i][1-i]),ha='center',va='center',
                color=[BLUE,ORANGE][i],weight='bold',fontsize=14,
                bbox=dict(facecolor='white',edgecolor='none',pad=1))
        x,y=points[i];s=-1 if i==0 else 1
        vertices=[(x+s*.12,y+.20),(x+s*1.02,y+.93),(x+s*1.02,y-.80),(x+s*.20,y-.12)]
        ax.add_patch(FancyArrowPatch(path=MPath(vertices,[MPath.MOVETO,MPath.CURVE4,MPath.CURVE4,MPath.CURVE4]),
                                    arrowstyle='-|>',mutation_scale=15,lw=2.6,color=[BLUE,ORANGE][i]))
        ax.text(x+s*.63,.43,str(matrix[i][i]),ha='center',va='center',weight='bold',fontsize=13,color=[BLUE,ORANGE][i])
        node(ax,(x,y),f'O{i+1}',[BLUE,ORANGE][i],radius=.28)
    ax.text(0,-1.04,'Loops = same capturer again\nArrows between nodes = a change of capturer',ha='center',va='center',fontsize=10,color='#526577')


def main():
    data=json.loads((HERE/'analysis.json').read_text())
    rows=data['cells']['matched_coexistence']
    eligible=[r for r in rows if r['condition']=='C']
    highest=max(eligible,key=lambda r:(r['captures'],-int(r['case_id'])))
    disjoint=max((r for r in eligible if r['both_fed'] and r['resource_overlap']==0),
                 key=lambda r:(r['captures'],-int(r['case_id'])))
    fig,axes=plt.subplots(2,2,figsize=(13,11))
    fig.patch.set_facecolor('white')
    fig.subplots_adjust(left=.065,right=.965,bottom=.16,top=.84,wspace=.28,hspace=.40)
    fig.text(.065,.957,'Feeding graphs: allocation and temporal order',fontsize=23,weight='bold',color=INK)
    fig.text(.065,.916,'EXP-002 · 44 paired bundles · Existing records · Exploratory analysis',fontsize=12,color='#526577')
    bipartite(axes[0,0],highest['resource_weights'],f'1  Shared sources, unequal captures',
              f"C case {highest['case_id']} · transitions 1–{highest['end']} · {highest['captures']} captures")
    bipartite(axes[0,1],disjoint['resource_weights'],'2  Separate sources within one world',
              f"C case {disjoint['case_id']} · transitions 1–{disjoint['end']} · {disjoint['captures']} captures")
    matrix=[[sum(r['succession_weights'][i][j] for r in eligible) for j in range(2)] for i in range(2)]
    succession(axes[1,0],matrix)
    ax=axes[1,1]
    ax.set_title('4  How often does the capturer change?',loc='left',fontweight='bold',fontsize=13,pad=24)
    ax.text(0,1.035,'Matched coexistence window in each B/C bundle',transform=ax.transAxes,color='#526577',fontsize=10)
    stats=[data['summaries']['matched_coexistence'][c] for c in ['B','C']]
    actual=np.array([100*(1-s['pooled_repeat_fraction']) for s in stats])
    expected=np.array([100*(1-s['pooled_repeat_resource_conditioned_null']) for s in stats])
    lows=np.array([100*(1-s['resource_conditioned_shuffle']['pooled_repeat_reference_95'][1]) for s in stats])
    highs=np.array([100*(1-s['resource_conditioned_shuffle']['pooled_repeat_reference_95'][0]) for s in stats])
    ax.bar(np.arange(2)-.18,actual,width=.31,color=GREEN,label='Observed')
    ax.bar(np.arange(2)+.18,expected,width=.31,color='#abb6c2',label='Reordered labels',
           yerr=np.vstack([expected-lows,highs-expected]),error_kw={'capsize':4,'ecolor':INK,'lw':1.2})
    for i,(a,b) in enumerate(zip(actual,expected)):
        ax.text(i-.18,a+1.5,f'{a:.1f}%',ha='center',fontsize=11,weight='bold',color=GREEN)
        ax.text(i+.18,highs[i]+1.5,f'{b:.1f}%',ha='center',fontsize=11,color='#526577')
    ax.set_xticks([0,1],['B · Invisible\n350 ordered links','C · Visible\n273 ordered links'])
    ax.set_ylim(0,68);ax.set_yticks([0,20,40,60],['0%','20%','40%','60%'])
    ax.set_axisbelow(True);ax.yaxis.grid(True,color='#e2e8ef');ax.tick_params(length=0,pad=8)
    for spine in ax.spines.values():spine.set_visible(False)
    ax.legend(loc='upper left',bbox_to_anchor=(0,1.005),ncols=2,frameon=False,fontsize=10)
    fig.text(.065,.108,'Top edges count captures; lower-left edges count consecutive-event links. P0/P1 are renewable food slots.',fontsize=10,color='#526577')
    fig.text(.065,.080,'Matched windows end before the first exhaustion in either B or C. Examples 1/2 were selected after analysis.',fontsize=10,color='#526577')
    fig.text(.065,.052,'Bars: fixed capture times and organism-by-prey totals; 2,000 reorderings. Whiskers are a 95% reference range, not a confidence interval.',fontsize=9,color='#526577')
    fig.text(.065,.027,'Arrows encode capture order, not communication or causal influence. Source: EXP-002 / 81539eb64f433793acd2a62e44da80a0b3308cd1',fontsize=9,color='#526577')
    fig.savefig(HERE/'feeding_graphs.svg',metadata={'Date':None})
    fig.savefig(HERE/'feeding_graphs.png',dpi=150)
    plt.close(fig)


if __name__=='__main__':main()
