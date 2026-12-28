"""Checks one plan of plan.py and writes it to art/prototype/out/landmarks/<map>.json for mock.py.   python one.py beijing"""
import json,os,sys
D=os.path.dirname(os.path.abspath(__file__)); F=D+'/plan.py'; T=D+'/../../../prototype/out/landmarks/'; os.makedirs(T,exist_ok=True)
src=open(F).read(); g={'__file__':F,'__name__':'m'}; exec(compile(src[:src.index('print("original maps')],'plan','exec'),g)
g['COMPARED']['none']=type('',(),{'blocked':g['np'].zeros((45,50),bool)})
p=g['PLANS'][sys.argv[1]]; k=g['check'](sys.argv[1],p)
json.dump({x:p.get(x,[]) for x in('mark','house','tower','rubble','base','contested','rigs','own','bunkers','road','area','block','hero','low')}|{'blob':p.get('blob',[]),'line':p.get('line',[]),'island':p.get('island',[]),'kind':[[str(c) for c in r] for r in k],'name':p['name']},open(T+'%s.json'%sys.argv[1],'w'),default=float,ensure_ascii=False)
