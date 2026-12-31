import sys; tag,a,b=sys.argv[1:4]
exec(open('/work/mm/v_poly/r2.py').read())
M,Z,T,now=load(a,b,tag); print('READY',tag,len(M),len(T),flush=True)
