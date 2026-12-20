"""Run after exporting the sectional and dining set. Preserve embedded images and geometry."""
from copy import deepcopy
import json
from pathlib import Path
import struct

assets = Path(__file__).resolve().parents[2] / 'public/3dmodels/living'


def update(name, edit):
    path = assets / (name + '.glb')
    data = path.read_bytes()
    size, kind = struct.unpack_from('<I4s', data, 12)
    assert kind == b'JSON'
    model = json.loads(data[20:20+size])
    edit(model)
    binary = data[20+size:]
    chunk = json.dumps(model, separators=(',', ':')).encode()
    chunk += b' ' * (-len(chunk) % 4)
    header = struct.pack('<4sIII4s', b'glTF', 2, 20+len(chunk)+len(binary), len(chunk), kind)
    path.write_bytes(header + chunk + binary)


def sectional(model):
    # The ivory pillow already uses the chair's exact linen maps and sheen.
    names = [m['name'] for m in model['materials']]
    ivory = names.index('Ivory | basketweave')
    for mesh in model['meshes']:
        for p in mesh['primitives']:
            if names[p['material']] == 'Oat | basketweave':
                p['material'] = ivory


def dining(model):
    materials = model['materials']
    names = [m['name'] for m in materials]
    linen = names.index('Biscuit linen')
    accent = deepcopy(materials[linen])
    accent['name'] = 'Dusty terracotta linen'
    # Compensate for the measured biscuit tint of the weave in linear light.
    target = bytes.fromhex('A65D40')
    mean = (216.477, 193.241, 165.764)
    tint = [((c + 14.025)/(base + 14.025))**2.4 for c, base in zip(target, mean)]
    accent['pbrMetallicRoughness']['baseColorFactor'] = tint + [1]
    # White linen sheen picks up the blue sky and washes the dyed fabric pink.
    # Tint the fibre highlights with the dye, keeping the woven surface relief.
    sheen = accent['extensions']['KHR_materials_sheen']
    sheen['sheenColorFactor'] = [.18*((c/255+.055)/1.055)**2.4 for c in target]
    accent['normalTexture']['scale'] = .6
    if accent['name'] in names:
        materials[names.index(accent['name'])] = accent
        return
    materials.append(accent)

    # All four chairs share meshes. Duplicate only the material bindings.
    variants = {}
    for parent in model['nodes']:
        if parent['name'] not in ('Chair 2', 'Chair 4'):
            continue
        for child in parent['children']:
            node = model['nodes'][child]
            index = node['mesh']
            mesh = model['meshes'][index]
            if not any(p['material'] == linen for p in mesh['primitives']):
                continue
            if index not in variants:
                variant = deepcopy(mesh)
                variant['name'] += ' | terracotta'
                for p in variant['primitives']:
                    if p['material'] == linen:
                        p['material'] = len(materials)-1
                variants[index] = len(model['meshes'])
                model['meshes'].append(variant)
            node['mesh'] = variants[index]
    assert len(variants) == 5


update('sectional', sectional)
update('dining-set', dining)
