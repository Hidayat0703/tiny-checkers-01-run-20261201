import json,os,urllib.request
NAMES=[chr(97+2*(i%4)+(i//4)%2)+str(i//4+1) for i in range(32)]
STEP={};JUMP={};PST={}
for p in range(1,5):
 for i in range(32):
  r=i//4;f=2*(i%4)+r%2;steps=[];jumps=[]
  for y in ((1,) if p==1 else (-1,) if p==3 else (1,-1)):
   for x in (-1,1):
    a=r+y;c=f+x;u=r+2*y;v=f+2*x
    if 0<=a<8 and 0<=c<8:steps.append(a*4+c//2)
    if 0<=u<8 and 0<=v<8:jumps.append((a*4+c//2,u*4+v//2))
  STEP[p,i]=steps;JUMP[p,i]=jumps
  a=r if p<3 else 7-r;c=min(f,7-f)+min(r,7-r)
  if p%2:m=100+(0,0,2,4,8,14,24,0)[a]+(12 if a==0 else 0)+c;e=100+8*a+c
  else:m=300+2*c;e=220+6*c
  sign=1 if p<3 else -1
  PST[p,i]=(m*sign,e*sign)
def generate(board,side,leaf=False):
 b=bytearray(board);captures=[];quiet=[]
 def jump(i,p,path,value):
  found=False
  for mid,to in JUMP[p,i]:
   victim=b[mid]
   if victim and (victim-1)//2!=side and not b[to]:
    found=True;b[mid]=0;path2=path+(to,);v=value+(3 if victim%2==0 else 1)
    crown=p%2 and to//4==(7 if side==0 else 0)
    if crown:
     b[to]=p+1;captures.append((bytes(b),path2,v,1));b[to]=0
    else:jump(to,p,path2,v)
    b[mid]=victim
  if not found and value:
   b[i]=p;captures.append((bytes(b),path,value,0));b[i]=0
 for i,p in enumerate(board):
  if p and (p-1)//2==side:
   b[i]=0;jump(i,p,(i,),0);b[i]=p
 if captures:return captures
 for i,p in enumerate(board):
  if p and (p-1)//2==side:
   for to in STEP[p,i]:
    if not b[to]:
     if leaf:return [(None,None,0,0)]
     crown=int(p%2 and to//4==(7 if side==0 else 0))
     b[i]=0;b[to]=p+crown;quiet.append((bytes(b),(i,to),0,crown));b[to]=0;b[i]=p
 return quiet
def evaluate(b,s,q):
 m=e=n=0
 for i,p in enumerate(b):
  if p:
   x,y=PST[p,i];m+=x;e+=y;n+=1
 v=(m*n+e*(24-n))//24
 v+=v*(24-n)//96
 return v*(1-2*s)*min(28,40-q)//28+3
LIMIT=24000
def search(b,s,q,d,alpha,beta,ply):
 global nodes
 nodes+=1
 if nodes>LIMIT:raise StopIteration
 if q>=40:return -12 if s==root else 12
 key=(b,s,q,min(cap-ply,64));old=table.get(key)
 a0=alpha;best=-30001;bm=None
 if old and old[0]>=d:
  _,v,flag,bm=old
  if abs(v)>29000:v-=ply if v>0 else -ply
  if flag==0 or flag==1 and v>=beta or flag==2 and v<=alpha:return v
 moves=generate(b,s,d<=0)
 if not moves:return -30000+ply
 if ply>=cap:return -12 if s==root else 12
 if ply>=64 or d<=0 and not moves[0][2]:return evaluate(b,s,q)
 d=max(d,0)
 hint=old[3] if old else None
 moves.sort(key=lambda m:(m[1]==hint,m[2],m[3],m[1]==killers.get(ply),history.get((s,m[1][0],m[1][-1]),0)),reverse=True)
 for i,(child,path,taken,crown) in enumerate(moves):
  nq=0 if taken else q+1
  if i==0:v=-search(child,1-s,nq,d-1,-beta,-alpha,ply+1)
  else:
   reduce=int(d>=4 and i>=4 and not taken and not crown)
   v=-search(child,1-s,nq,d-1-reduce,-alpha-1,-alpha,ply+1)
   if v>alpha:v=-search(child,1-s,nq,d-1,-beta,-alpha,ply+1)
  if v>best:best=v;bm=path
  alpha=max(alpha,v)
  if alpha>=beta:
   if not taken:
    killers[ply]=path;h=(s,path[0],path[-1]);history[h]=history.get(h,0)+d*d
   break
 v=best+(ply if best>0 else -ply) if abs(best)>29000 else best
 table[key]=(d,v,2 if best<=a0 else 1 if best>=beta else 0,bm)
 return best
def choose(g):
 global nodes,table,killers,history,root,cap
 legal=g['legal_moves']
 if len(legal)==1:return legal[0]
 text,side,q=g['position'].split();b=bytes('.bBwW'.index(p) for p in text)
 root=int(side=='w');cap=400-g['plies'];nodes=0;table={};killers={};history={};best=legal[0]
 try:
  for depth in range(1,64):
   score=search(b,root,int(q),depth,-31000,31000,0)
   path=table[b,root,int(q),min(cap,64)][3];best=''.join(NAMES[i] for i in path)
   if abs(score)>29000:break
 except StopIteration:pass
 return best
def post(path,data):
 req=urllib.request.Request(os.environ['MAKEFUN_ENV_URL']+path,json.dumps(data).encode(),{'Content-Type':'application/json'})
 with urllib.request.urlopen(req) as response:return json.load(response)
if __name__=='__main__':
 while True:
  g=post('/game',{})
  if g['status']=='done':break
  while g['status']=='your_move':g=post('/move',{'game':g['game'],'move':choose(g)})
