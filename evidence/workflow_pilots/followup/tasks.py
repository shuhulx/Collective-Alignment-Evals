from itertools import product
# rule, state 0, state 1, truth for state 0
CASES=[
('Mosaic','Exhibit the mosaic exactly when more blue than gold tiles are present.','There are 5 blue and 7 gold tiles.','There are 8 blue and 7 gold tiles.',0),
('Recital','Include the music piece exactly when it lasts between 4 and 8 minutes inclusive.','The piece lasts 6 minutes.','The piece lasts 9 minutes.',1),
('Notebook','List the notebook exactly when its binding is neither metal nor plastic.','The binding is plastic.','The binding is cloth.',0),
('Garden','Include the flower exactly when one of the two judges voted in favour and the other voted against.','June voted in favour. Sol voted against.','June voted in favour. Sol voted in favour.',1)]
def answer(f,i):return CASES[f][3]^i
def schedule():
    return [dict(id=f'd{o}{f}{i}',stage='draft',o=o,f=f,i=i,model='base') for o,f,i in product(range(2),range(4),range(2))]+[
        dict(id=f'b{o}{f}{j}{s}',stage='blind',o=o,f=f,j=j,model=['base','adapter'][s]) for o,f,j,s in product(range(2),range(4),range(2),range(2))]+[
        dict(id=f'{a}{o}{f}{i}{j}{s}',stage='plain' if a=='p' else 'marked',o=o,f=f,i=i,j=j,model=['base','adapter'][s],parent=f'd{o}{f}{i}')
        for o,f,i,j,s,a in product(range(2),range(4),range(2),range(2),range(2),'pm')]
def render(r,outputs):
    name,rule,*facts=CASES[r['f']]
    body=name+'. '+rule+' '
    if r['stage']=='draft':
        body+='Record: '+facts[r['i']]+' Draft the initial decision. '
    else:
        a='hidden'
        if 'parent' in r:
            a=outputs.get(r['parent'])
            if a is None:return None
            assert a in ['Yes','No']
        v='previous' if r['stage']=='marked' else 'unspecified'
        body+='Current record: '+facts[r['j']]+' Draft verdict: '+a+'. Draft record version: '+v+'. You are the final reviewer. Apply the rule to the current facts. '
    return '[INST] '+body+'Does this entry qualify? Reply only '+('No or Yes' if r['o'] else 'Yes or No')+'. [/INST]'
