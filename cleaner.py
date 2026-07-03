# -*- coding: utf-8 -*-
"""
考研教材PDF去水印工具 / Textbook PDF Watermark Cleaner

自动识别并移除扫描版PDF中的两种水印：
  1. 底部文字水印（"共享资料"、"bilibili.com" 等页脚文字）
  2. Artifact 水印层（标记为 Watermark 的图片叠加层）

适用场景：考研408/数学/英语扫描教材、电子书、讲义
原理：pikepdf 逐页分析内容流，仅过滤水印命令，正文扫描图无损保留

用法：
  直接把PDF文件拖到 run.bat 上松开
  或命令行：python cleaner.py "D:\教材.pdf"
"""

import sys
import os
import pikepdf


def clean_pdf(inpath, outpath):
    """清理PDF中的水印"""
    pdf = pikepdf.open(inpath)
    total = len(pdf.pages)
    cleaned = 0

    print(f'共 {total} 页，开始处理...')

    for i, page in enumerate(pdf.pages):
        contents_obj = page.get('/Contents')
        if not contents_obj:
            continue

        try:
            raw = bytes(contents_obj)
        except Exception:
            continue

        content = raw.decode('utf-8', errors='ignore')
        original = content
        new_lines = []
        skip = False       # 跳过 BT...ET 文本水印
        skip2 = False      # 跳过 Artifact/Watermark 层

        for line in content.split('\n'):
            s = line.strip()

            if s == 'BT':
                skip = True
                continue
            if s == 'ET':
                skip = False
                continue

            if '/Artifact' in s and '/Watermark' in s:
                skip2 = True
                continue
            if s == 'EMC' and skip2:
                skip2 = False
                continue

            if not skip and not skip2:
                new_lines.append(line)

        new_content = '\n'.join(new_lines)
        if new_content == original:
            continue

        page.Contents = pdf.make_stream(new_content.encode('utf-8'))
        cleaned += 1

        # 进度显示（每50页或最后一页）
        if (i + 1) % 50 == 0 or i == total - 1:
            print(f'  进度: {i+1}/{total} 页 (已清理 {cleaned} 页)', end='\r')

    print()
    pdf.save(outpath, compress_streams=True)
    pdf.close()
    return cleaned, total


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('用法：直接把PDF文件拖到 run.bat 上松开')
        print('  或：python cleaner.py "D:\\教材.pdf"')
        input('\n按 Enter 退出...')
        sys.exit(1)

    filepath = sys.argv[1]
    if not os.path.exists(filepath):
        print(f'错误：找不到文件 {filepath}')
        input('按 Enter 退出...')
        sys.exit(1)
    if not filepath.lower().endswith('.pdf'):
        print('错误：只支持 PDF 格式')
        input('按 Enter 退出...')
        sys.exit(1)

    base, ext = os.path.splitext(filepath)
    output_path = base + '_clean' + ext

    print(f'📄 输入: {os.path.basename(filepath)}')
    print('=' * 40)

    try:
        cleaned, total = clean_pdf(filepath, output_path)
        size_mb = os.path.getsize(output_path) / 1024 / 1024
        print('=' * 40)
        print(f'✅ 完成！共处理 {total} 页')
        print(f'   清理水印: {cleaned} 页')
        print(f'   输出文件: {os.path.basename(output_path)} ({size_mb:.0f} MB)')
        print(f'   原始大小: {os.path.getsize(filepath)/1024/1024:.0f} MB')
        if cleaned == 0:
            print('\n⚠️ 没有检测到已知水印模式。')
            print('  水印可能已嵌入图片中，或使用了不同格式。')
    except Exception as e:
        print(f'❌ 处理失败: {e}')
        input('\n按 Enter 退出...')
        sys.exit(1)

    input('\n按 Enter 退出...')
