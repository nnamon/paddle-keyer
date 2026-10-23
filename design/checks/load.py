import json, re, sys, os
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
G = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'zip')
YC = 30.85

def circuit():
    return json.load(open(B + '/final.circuit.json'))

def design():
    return json.load(open(B + '/design.json'))

def pads(d=None):
    """list of dict(ref, pin, layer, x, y, w, h, shape, kind) from circuit JSON."""
    d = d or circuit()
    sc = {e['source_component_id']: e['name'] for e in d if e['type'] == 'source_component'}
    pc = {e['pcb_component_id']: sc[e['source_component_id']] for e in d if e['type'] == 'pcb_component'}
    out = []
    for e in d:
        if e['type'] in ('pcb_smtpad', 'pcb_plated_hole'):
            hints = e.get('port_hints') or []
            pin = next((h for h in hints if re.fullmatch(r'pin\d+', h)), None)
            if pin is None:
                pin = next((h for h in hints if re.fullmatch(r'\d+', h)), None)
                pin = 'pin' + pin if pin else str(hints)
            ref = pc.get(e.get('pcb_component_id'), '?')
            if e['type'] == 'pcb_smtpad':
                out.append(dict(ref=ref, pin=pin, layer=e['layer'], x=e['x'], y=e['y'], w=e.get('width', e.get('radius', 0) * 2),
                                h=e.get('height', e.get('radius', 0) * 2), shape=e['shape'], kind='smt', rot=e.get('ccw_rotation', 0), raw=e))
            else:
                out.append(dict(ref=ref, pin=pin, layer='both', x=e['x'], y=e['y'], w=e.get('outer_width', e.get('outer_diameter')),
                                h=e.get('outer_height', e.get('outer_diameter')), shape=e['shape'], kind='pth', rot=0, raw=e))
    return out
