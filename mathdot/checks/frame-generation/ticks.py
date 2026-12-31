"""ticks.py <folder...>: shown pictures a second and how even the gaps are, from <folder>/ticks.txt"""
import sys,statistics as st
for l in sys.argv[1:]:
    t=open(f'{l}/ticks.txt').read().split()
    for k,name in(('r','real '),('s','shown')):
        a=[int(x[1:])/1000 for x in t if x[0]==k]; g=sorted(b-c for b,c in zip(a[1:],a))
        if len(g)<10: print(l,name,'too few',len(g)); continue
        q=lambda p:g[int(p*(len(g)-1))]
        print(f'{l:14} {name} {1000*len(g)/(a[-1]-a[0]):6.1f} a second; gap ms: middle {st.median(g):5.2f}, 5% {q(.05):5.2f}, 95% {q(.95):5.2f}, 99% {q(.99):5.2f}, most {g[-1]:6.2f}')
