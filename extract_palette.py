"""提取两张色卡图的 40 色 RGB，按 HSV 分类编号，画预览色卡 + 图纸样式 demo"""
import json
import os
import random
import colorsys
from PIL import Image, ImageDraw, ImageFont
import numpy as np

WORKDIR = r'C:\Users\Administrator\Documents\MapGenerater'
FIG1 = r'C:\Users\Administrator\.minimax\v2\assets\2026\08\10\11-54-59-905-asset_20260810-115459-905_4757feb6a8ca_dd931ad2-82dc4238b92f6a707f9c410d82cf981f.jpg'
FIG2 = r'C:\Users\Administrator\.minimax\v2\assets\2026\08\10\11-54-59-912-asset_20260810-115459-912_95914491dc7c_3fc41253-4d6dd8e168d0cb497a0fe8b62b021b7b.jpg'


def extract_grid_colors(img_path, rows, cols, edge_pad=0.04):
    """在等分网格中心采样色块平均 RGB"""
    img = Image.open(img_path).convert('RGB')
    arr = np.array(img)
    h, w, _ = arr.shape
    mx, my = int(w * edge_pad), int(h * edge_pad)
    cw = (w - 2 * mx) / cols
    ch = (h - 2 * my) / rows
    out = []
    for r in range(rows):
        for c in range(cols):
            cx = int(mx + cw * (c + 0.5))
            cy = int(my + ch * (r + 0.5))
            half_w = max(2, int(cw * 0.18))
            half_h = max(2, int(ch * 0.18))
            patch = arr[max(0, cy - half_h):cy + half_h, max(0, cx - half_w):cx + half_w]
            avg = patch.reshape(-1, 3).mean(axis=0).astype(int)
            out.append({
                'rgb': (int(avg[0]), int(avg[1]), int(avg[2])),
                'src': os.path.basename(img_path),
                'src_row': r,
                'src_col': c,
            })
    return out


def classify(rgb):
    """按 HSV 返回家族字母 + 排序 key（亮→暗）"""
    r, g, b = rgb
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    hue = h * 360
    if v < 0.18:
        return 'BL', -v
    if s < 0.12:
        if v > 0.85:
            return 'W', -v
        return 'GY', -v
    if hue < 15 or hue >= 345:
        return 'R', -v
    if hue < 45:
        return 'O', -v
    if hue < 70:
        return 'Y', -v
    if hue < 165:
        return 'G', -v
    if hue < 200:
        return 'C', -v
    if hue < 260:
        return 'B', -v
    if hue < 320:
        return 'PU', -v
    return 'P', -v


def luminance(rgb):
    return (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255


def get_font(size, bold=False):
    """尝试加载系统中文字体"""
    candidates = [
        r'C:\Windows\Fonts\msyhbd.ttc' if bold else r'C:\Windows\Fonts\msyh.ttc',
        r'C:\Windows\Fonts\simhei.ttf',
        r'C:\Windows\Fonts\simsun.ttc',
        r'C:\Windows\Fonts\arialbd.ttf' if bold else r'C:\Windows\Fonts\arial.ttf',
    ]
    for c in candidates:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def assign_labels(colors):
    seen = []
    buckets = {}
    for i, c in enumerate(colors):
        fam, key = classify(c['rgb'])
        if fam not in buckets:
            buckets[fam] = []
            seen.append(fam)
        buckets[fam].append((c['rgb'], i, key))
    # 家族按出现顺序
    labels = [None] * len(colors)
    for fam in seen:
        items = sorted(buckets[fam], key=lambda x: x[2])  # -v 升序 = 亮→暗
        for seq, (rgb, idx, _) in enumerate(items, 1):
            labels[idx] = f'{fam}{seq}'
    return labels, seen


def draw_palette_preview(colors, labels, seen, out_path):
    W, H = 1600, 1020
    img = Image.new('RGB', (W, H), 'white')
    draw = ImageDraw.Draw(img)

    font_title = get_font(30, bold=True)
    font_label = get_font(38, bold=True)
    font_small = get_font(18)

    draw.text((60, 22), '色卡预览 v0.1  ·  40 色 (图1: 24 + 图2: 16)',
              fill='black', font=font_title)

    cols, rows = 8, 5
    cell = 160
    mx, my = 80, 100
    gap = 12

    for i, (c, label) in enumerate(zip(colors, labels)):
        r = i // cols
        col = i % cols
        x0 = mx + col * (cell + gap)
        y0 = my + r * (cell + gap)
        x1, y1 = x0 + cell, y0 + cell
        rgb = c['rgb']
        draw.rectangle([x0, y0, x1, y1], fill=rgb, outline='#333', width=2)
        l = luminance(rgb)
        tcol = 'black' if l > 0.5 else 'white'
        bbox = draw.textbbox((0, 0), label, font=font_label)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((x0 + (cell - tw) / 2, y0 + (cell - th) / 2 - 4),
                  label, fill=tcol, font=font_label)
        # 角标：源位置
        tag = f"{c['src']} r{c['src_row']+1}c{c['src_col']+1}"
        draw.text((x0 + 6, y1 - 22), tag, fill=tcol, font=font_small)

    # 底部图例
    legend_y = my + rows * (cell + gap) + 10
    fam_name = {
        'BL': '黑', 'W': '白', 'GY': '灰', 'R': '红', 'P': '粉',
        'O': '橙', 'Y': '黄', 'G': '绿', 'C': '青', 'B': '蓝',
        'PU': '紫', 'BR': '棕'
    }
    x = 80
    draw.text((60, legend_y), '家族 →', fill='black', font=font_title)
    x = 200
    for fam in seen:
        draw.text((x, legend_y + 6), f"{fam}={fam_name.get(fam, '?')}",
                  fill='black', font=font_small)
        x += 110

    img.save(out_path)
    print(f'Saved {out_path}')


def draw_style_demo(out_path):
    """24x24 模拟图纸：色块 alpha=0.5 + 自动反色编号 + 网格 + 坐标"""
    cell = 42
    grid_n = 24
    m_left, m_top, m_right, m_bottom = 70, 70, 50, 50
    grid_w = cell * grid_n
    grid_h = cell * grid_n
    W = m_left + grid_w + m_right
    H = m_top + grid_h + m_bottom + 60  # 标题区

    bg = Image.new('RGBA', (W, H), 'white')

    # 底层：示例图案（让半透明效果可见）
    base = Image.new('RGBA', (grid_w, grid_h), 'white')
    bd = ImageDraw.Draw(base)
    bd.ellipse([40, 40, grid_w - 40, grid_h - 40], fill=(255, 220, 180, 255))
    bd.rectangle([grid_w // 3, grid_h // 3, 2 * grid_w // 3, 2 * grid_h // 3],
                 fill=(180, 220, 255, 255))
    bd.ellipse([grid_w // 2 - 40, grid_h // 2 - 40, grid_w // 2 + 40, grid_h // 2 + 40],
               fill=(255, 200, 200, 255))

    # 模拟用色（从分类里挑）
    demo_palette = [
        ('R1', (220, 60, 60)),
        ('P1', (240, 160, 170)),
        ('O1', (240, 130, 50)),
        ('Y1', (240, 200, 60)),
        ('G1', (170, 200, 80)),
        ('C1', (80, 190, 200)),
        ('B1', (70, 90, 200)),
        ('PU1', (140, 80, 170)),
        ('BR1', (130, 90, 60)),
        ('BL1', (30, 30, 30)),
        ('W1', (240, 240, 240)),
        ('GY1', (150, 150, 150)),
    ]

    # 上层：图纸
    fg = Image.new('RGBA', (grid_w, grid_h), (255, 255, 255, 0))
    fd = ImageDraw.Draw(fg)
    font_lbl = get_font(20, bold=True)

    random.seed(7)
    for r in range(grid_n):
        for c in range(grid_n):
            x0, y0 = c * cell, r * cell
            label, rgb = random.choice(demo_palette)
            rgba = (rgb[0], rgb[1], rgb[2], 128)  # alpha 0.5
            fd.rectangle([x0, y0, x0 + cell, y0 + cell], fill=rgba)
            l = luminance(rgb)
            tcol = (0, 0, 0, 255) if l > 0.5 else (255, 255, 255, 255)
            bbox = fd.textbbox((0, 0), label, font=font_lbl)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            fd.text((x0 + (cell - tw) / 2, y0 + (cell - th) / 2 - 2),
                    label, fill=tcol, font=font_lbl)

    # 网格线
    for i in range(grid_n + 1):
        fd.line([(i * cell, 0), (i * cell, grid_h)], fill=(0, 0, 0, 80), width=1)
        fd.line([(0, i * cell), (grid_w, i * cell)], fill=(0, 0, 0, 80), width=1)
    # 加粗外框
    fd.rectangle([0, 0, grid_w, grid_h], outline=(0, 0, 0, 255), width=2)

    # 坐标层
    coord_layer = Image.new('RGBA', (W, H), (255, 255, 255, 0))
    cd = ImageDraw.Draw(coord_layer)
    font_c = get_font(18)
    for i in range(grid_n):
        # 列号
        s = str(i + 1)
        bbox = cd.textbbox((0, 0), s, font=font_c)
        tw = bbox[2] - bbox[0]
        cd.text((m_left + i * cell + (cell - tw) / 2, 30), s, fill='black', font=font_c)
        # 行号 A-X
        s = chr(ord('A') + i) if i < 26 else f'?{i}'
        bbox = cd.textbbox((0, 0), s, font=font_c)
        th = bbox[3] - bbox[1]
        cd.text((30, m_top + i * cell + (cell - th) / 2 - 2), s, fill='black', font=font_c)

    # 合成
    bg.paste(base, (m_left, m_top))
    bg.alpha_composite(fg, (m_left, m_top))
    bg.alpha_composite(coord_layer)

    # 标题
    title_layer = Image.new('RGBA', (W, H), (255, 255, 255, 0))
    td = ImageDraw.Draw(title_layer)
    td.text((20, 5), '图纸样式 demo  ·  色块 alpha=0.5  ·  自动反色编号  ·  网格 + 坐标',
            fill='black', font=get_font(20, bold=True))

    bg.alpha_composite(title_layer)
    bg.convert('RGB').save(out_path)
    print(f'Saved {out_path}')


if __name__ == '__main__':
    print('Extracting...')
    fig1 = extract_grid_colors(FIG1, 6, 4)
    fig2 = extract_grid_colors(FIG2, 4, 4)
    all_colors = fig1 + fig2
    print(f'fig1: {len(fig1)} colors, fig2: {len(fig2)} colors')

    labels, seen = assign_labels(all_colors)
    print('Families seen:', seen)
    for c, l in zip(all_colors, labels):
        print(f"  {l:>4}  RGB{c['rgb']}  <- {c['src']} r{c['src_row']+1}c{c['src_col']+1}")

    draw_palette_preview(all_colors, labels, seen, os.path.join(WORKDIR, 'palette_preview.png'))
    draw_style_demo(os.path.join(WORKDIR, 'style_demo.png'))

    # 写 palette.json（项目最终用的色卡）
    palette = []
    for c, lbl in zip(all_colors, labels):
        palette.append({
            'id': lbl,
            'rgb': list(c['rgb']),
            'hex': '#{:02X}{:02X}{:02X}'.format(*c['rgb']),
            'src': c['src'],
            'src_row': c['src_row'],
            'src_col': c['src_col'],
        })
    with open(os.path.join(WORKDIR, 'palette.json'), 'w', encoding='utf-8') as f:
        json.dump({'colors': palette, 'families': seen}, f, ensure_ascii=False, indent=2)
    print('Saved palette.json')
