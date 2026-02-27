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
        if clip.MaterialTag(p) is None:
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
        # extract texture data for the material
        textures = clip.copy_textures(material)
        if textures is not None:
            mat_data['textures'] = textures
        clip.materials.append(mat_data)
    if len(clip.materials) == 0:
        return None
    return clip.materials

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
            return mat

def find_material_item(clip, name):
    return find_item_by_name(clip, name, 'advancedMaterial')

def paste_textures(clip, material, mask):
    base_dir = clip.data.get('metadata', {}).get('custom', {}).get('base_dir', None)
    for tex in material.get('textures', []):
        effect = clip.get_type_name(tex.get('type', ''))
        if not effect:
            continue
        img_path = tex.get('image')
        uv_map_name = tex.get('uv_map') or ''
        if not img_path:
            continue
        if base_dir and not os.path.isabs(img_path):
            candidate = os.path.join(base_dir, img_path)
            if os.path.exists(candidate):
                img_path = candidate
        name = os.path.basename(img_path)
        #print(f"image_path {img_path} name {name}")
        layer = find_item_by_name(clip, name, 'imageMap')
        if layer is None:
            layer = clip.scene.addItem('imageMap')
            layer.SetName(name)
            layer.channel('effect').set(effect)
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
        if item_txtrLocator is None:
            item = clip.scene.addItem('txtrLocator')
            graph.AddLink(layer, item)
            item.channel('projType').set('uv')
            if uv_map_name:
                item.channel('uvMap').set(uv_map_name)