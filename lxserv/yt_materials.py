'''
YT-Bridge for Modo

Copyright (C) 2026 Yoshiaki Tazaki All Rights Reserved

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.

'''

import lx
import os

# Copy Modo item into clipboard
def copy(clip):
    if len(clip.polygon_ids) == 0:
        return None
    use_mask_all = True
    for id in clip.polygon_ids:
        p = clip.Polygon(id)
        tag = clip.MaterialTag(p)
        if tag is None or tag == 'Default':
            use_mask_all = False
            break
    # Query Existing Materials
    clip.materials = []
    for material in clip.scene.items("advancedMaterial"):
        mask = material.parent
        if not mask or mask.type != 'mask':
            if use_mask_all:
                continue
            name = 'Default'
        else:
            name = mask.channel('ptag').get()
        diffCol = material.channel('diffCol').get()

        mat_data = {
            'name': name,
            'base_color': diffCol
        }
        mat_data['roughness'] = material.channel('rough').get()
        # extract texture data for the material
        textures, displacements = copy_textures(clip, material)
        if textures is not None:
            mat_data['textures'] = textures
        if displacements is not None:
            mat_data['displacements'] = displacements
        clip.materials.append(mat_data)
    if len(clip.materials) == 0:
        return None
    return clip.materials

# get Blender's type name from effect channel of 'imageMap' item
def get_effect_name(clip, layer):
    channel = layer.channel("effect")
    if channel is None:
        return None
    effect = channel.get()
    if effect == 'diffColor':
        return 'base_color'
    elif effect == 'normal':
        return 'normal'
    elif effect == 'rough':
        return 'roughness'
    elif effect == 'displace':
        return 'displacement'
    elif effect == 'vectorDisplace':
        return 'vector_displacement'
    return effect

def get_type_name(clip, type):
    if type == 'base_color':
        return 'diffColor'
    elif type == 'normal':
        return 'normal'
    elif type == 'roughness':
        return 'rough'
    elif type == 'displacement':
        return 'displace'
    elif type == 'vector_displacement':
        return 'vectorDisplace'
    return type

def get_imageMap_items(clip):
    return [item for item in clip.scene.items() if item.type == 'imageMap']

# extract textures from the material
def copy_textures(clip, material):
    # mask item must be the parent of material
    mask = material.parent
    textures = []
    displacements = []
    # iterate all child items under mask item
    if not mask:
        layers = get_imageMap_items(clip)
    else:
        layers = mask.children()
    if not layers:
        return None
    for layer in layers:
        # imageMap may have texture image and uv map
        if layer.type == 'imageMap':
            # convert Modo's effect name to Blender's one
            effect = get_effect_name(clip, layer)
            if effect is None:
                continue
            texture = {
                'name': layer.name,
                'type': effect,
                'uv_map': None,
                'image': None
            }
            # find texture locator and videoStill item linking to the image map
            for it in layer.itemGraph (lx.symbol.sGRAPH_SHADELOC).forward ():
                # Texture Locator
                if it.type == 'txtrLocator':
                    # check if the projection type is 'uv'
                    channel = it.channel("projType")
                    if channel is None:
                        continue
                    projType = channel.get()
                    if projType != 'uv':
                        continue
                    # get UV map name
                    channel = it.channel("uvMap")
                    if channel is None:
                        continue
                    uvmap = channel.get()
                    texture['uv_map'] = uvmap
                # Video Still (image file)
                elif it.type == 'videoStill' or  it.type == 'videoBlank':
                    channel = it.channel("filename")
                    if channel is None:
                        continue
                    filename = channel.get()
                    fileSrv = lx.service.File()
                    #print(f"image filename {filename} {fileSrv.ToLocalAlias(filename)}")
                    texture['image'] = fileSrv.ToLocalAlias(filename)
                    channel = it.channel("colorspace")
                    if channel is None:
                        continue
                    colorspace = convert_colorspace_from(channel.get())
                    if colorspace is not None:
                        texture['colorspace'] = colorspace

            if texture['uv_map'] is not None and texture['image'] is not None:
                textures.append(texture)
    if len(textures) == 0 and len(displacements) == 0:
        return None, None
    return textures, displacements

# Paste object data of clipboard to Modo object
def paste(clip, materials):
    for material in materials:
        name = material.get('name', '')
        col = material.get('base_color', ())
        mat_name = 'M_' + name
        mat = find_material_item(clip, mat_name)
        if mat is not None:
            if clip.replace_material:
                clip.scene.removeItems(mat, children=True)
            else:
                continue
        mat = clip.scene.addMaterial(name=mat_name)
        mat.channel('diffCol').set(col)
        if 'roughness' in material:
            mat.channel('rough').set(material.get('roughness', 0.4))
        mask = find_item_by_name(clip, name, 'mask')
        if mask is not None and clip.replace_material:
            clip.scene.removeItems(mask, children=True)
            mask = None
        if mask is None:
            mask = clip.scene.addItem('mask', name=name)
            mask.channel('ptag').set(name)
        mat.setParent(mask, index=1)
        paste_textures(clip, material, mask)

def find_item_by_name(clip, name, type):
    for material in clip.scene.items(type):
        if material.name == name:
            return material

def find_imageMap_by_name(clip, name, effect):
    for layer in clip.scene.items('imageMap'):
        if layer.name == name:
            if layer.channel('effect').get() == effect:
                return layer

def find_material_item(clip, name):
    return find_item_by_name(clip, name, 'advancedMaterial')

def paste_textures(clip, material, mask):
    base_dir = clip.data.get('metadata', {}).get('custom', {}).get('base_dir', None)
    for tex in material.get('textures', []):
        effect = get_type_name(clip, tex.get('type', ''))
        if not effect:
            continue
        img_path = tex.get('image')
        uv_map_name = tex.get('uv_map') or ''
        if not img_path:
            continue
        colorspace = convert_colorspace_to(tex.get('colorspace'))
        if base_dir and not os.path.isabs(img_path):
            candidate = os.path.join(base_dir, img_path)
            if os.path.exists(candidate):
                img_path = candidate
        name = os.path.basename(img_path)
        layer = find_imageMap_by_name(clip, name, effect)
        if layer is None:
            layer = clip.scene.addItem('imageMap')
            layer.SetName(name)
            try:
                layer.channel('effect').set(effect)
            except Exception:
                pass
            layer.setParent(mask, index=1)
        graph = layer.itemGraph(lx.symbol.sGRAPH_SHADELOC)
        item_image = None
        item_txtrLocator = None
        for it in graph.forward():
            #print(f"linked item {it.name} type {it.type}")
            if it.type == 'videoStill':
                it.channel('filename').set(img_path)
                item_image = it
            elif it.type == 'txtrLocator':
                it.channel('projType').set('uv')
                if uv_map_name:
                    it.channel('uvMap').set(uv_map_name)
                item_txtrLocator = it
        if item_image is None:
            item = clip.scene.addItem('videoStill')
            graph.AddLink(layer, item)
            item.channel('filename').set(img_path)
            if colorspace:
                item.channel('colorspace').set(colorspace)
        if item_txtrLocator is None:
            item = clip.scene.addItem('txtrLocator')
            graph.AddLink(layer, item)
            item.channel('projType').set('uv')
            if uv_map_name:
                item.channel('uvMap').set(uv_map_name)

def convert_colorspace_from(colorspace):
    if colorspace is None:
        return None
    if 'sRGB' in colorspace:
        return 'sRGB'
    elif '(none)' in colorspace:
        return 'Non-Color'
    else:
        return None

def convert_colorspace_to(colorspace):
    if colorspace is None:
        return None
    if 'sRGB' in colorspace:
        return 'nuke-default:sRGB'
    elif 'Non-Color' in colorspace:
        return '(none)'
    else:
        return None