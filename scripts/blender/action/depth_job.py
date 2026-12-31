import sys,os; D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D); from depth_pass import pack
os.makedirs(D+'/depth',exist_ok=True)
for a in sys.argv[sys.argv.index('--')+1:]: e,p,f,n=a.split(','); pack(e,D+'/depth/'+p,float(f),float(n))
