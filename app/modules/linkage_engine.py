"""
联动引擎 v2 — 读取源数据，写入目标文件，生成带日期新文件
支持：
  · Word 全文搜索替换（段落 + 表格 + 页眉页脚）
  · Excel 指定 Sheet+单元格 读取 / 写入（保留格式）
  · Word 段落关键词搜索 → 读取段落文本
  · 文件名联动（固定文本 或 Excel 数据）
  · 修改后另存为新文件（原名 + _联动_YYYYMMDD + 序号去重）
"""
import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any


# ─── 1. 读取数据源 ─────────────────────────────────────────────────────────────

def read_value(source_type: str, source_detail: str, source_file: str = '') -> str:
    """
    从来源读取一个字符串值。
    source_type:
        'fixed'       — source_detail 就是值本身
        'excel_cell'  — source_detail 格式: 'Sheet1!B2' 或 'B2'
        'word_search' — source_detail 是关键词，返回该关键词所在段落全文
    source_file: 文件路径（fixed 时可为空）
    """
    try:
        if source_type == 'fixed':
            return source_detail or ''
        elif source_type == 'excel_cell':
            return _read_excel_cell(source_file, source_detail)
        elif source_type == 'word_search':
            return _read_word_paragraph(source_file, source_detail)
    except Exception as e:
        print(f"[linkage] read_value error ({source_type}): {e}")
    return ''


def _read_excel_cell(path: str, cell_addr: str) -> str:
    """读取 Excel 指定单元格。格式: 'Sheet1!B2' 或 'B2'"""
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True)
    if '!' in cell_addr:
        sheet_name, cell = cell_addr.split('!', 1)
        sheet_name = sheet_name.strip().strip("'\"")
        ws = wb[sheet_name] if sheet_name in wb.sheetnames else wb.active
    else:
        ws = wb.active
        cell = cell_addr
    val = ws[cell.strip().upper()].value
    wb.close()
    if val is None:
        return ''
    # 数值类型去掉多余小数点（如 1.0 → 1）
    if isinstance(val, float) and val == int(val):
        return str(int(val))
    return str(val)


def _read_word_paragraph(path: str, keyword: str) -> str:
    """在 Word 中搜索包含 keyword 的段落，返回该段落全文"""
    import docx
    doc = docx.Document(path)
    for para in doc.paragraphs:
        if keyword in para.text:
            return para.text.strip()
    # 表格中也找
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    if keyword in para.text:
                        return para.text.strip()
    return ''


# ─── 2. 写入目标文件 ───────────────────────────────────────────────────────────

def apply_word_replace(doc_path: str, search_text: str, new_value: str) -> bool:
    """
    Word 全文搜索替换：段落 + 表格 + 页眉 + 页脚。
    处理 run 被拆散问题（通过重组段落 runs 的方式）。
    返回是否找到并替换。
    """
    import docx
    doc = docx.Document(doc_path)
    found = False

    def replace_in_para(para):
        nonlocal found
        if search_text not in para.text:
            return
        # 逐 run 查找，处理 run 拆散情况：先拼接全文，再分配回 run
        full_text = ''.join(r.text for r in para.runs)
        if search_text in full_text:
            new_text = full_text.replace(search_text, new_value)
            # 把修改后的文字放回第一个 run，其余清空
            if para.runs:
                para.runs[0].text = new_text
                for r in para.runs[1:]:
                    r.text = ''
            found = True

    for para in doc.paragraphs:
        replace_in_para(para)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    replace_in_para(para)
    for section in doc.sections:
        for hdr_ftr in [section.header, section.footer,
                        section.even_page_header, section.even_page_footer,
                        section.first_page_header, section.first_page_footer]:
            try:
                if hdr_ftr:
                    for para in hdr_ftr.paragraphs:
                        replace_in_para(para)
            except Exception:
                pass

    if found:
        doc.save(doc_path)
    return found


def apply_excel_write(wb_path: str, cell_addr: str, new_value: str) -> bool:
    """
    Excel 指定单元格写入，保留单元格格式（字体/颜色/对齐等）。
    cell_addr 格式: 'Sheet1!B2' 或 'B2'
    尝试将数值字符串还原为数字写入，以保证格式显示正常。
    """
    import openpyxl
    wb = openpyxl.load_workbook(wb_path)
    if '!' in cell_addr:
        sheet_name, cell = cell_addr.split('!', 1)
        sheet_name = sheet_name.strip().strip("'\"")
        ws = wb[sheet_name] if sheet_name in wb.sheetnames else wb.active
    else:
        ws = wb.active
        cell = cell_addr

    # 尝试转为数值
    write_val: Any = new_value
    try:
        if '.' in new_value:
            write_val = float(new_value)
        else:
            write_val = int(new_value)
    except (ValueError, TypeError):
        write_val = new_value  # 保持字符串

    ws[cell.strip().upper()].value = write_val
    wb.save(wb_path)
    wb.close()
    return True


# ─── 3. 文件输出（带日期，不覆盖原文件）────────────────────────────────────────

def build_output_path(original_path: str, output_dir: str,
                      filename_replacements: list = None) -> str:
    """
    生成输出文件路径：
      · 原文件名 + _联动_YYYYMMDD（序号去重）
      · filename_replacements: [{'search': '模板', 'replace_value': '广州项目'}, ...]
        按顺序替换文件名（不含扩展名）中的字符串
    """
    src = Path(original_path)
    stem = src.stem
    suffix = src.suffix
    date_str = datetime.now().strftime('%Y%m%d')

    # 文件名联动替换
    if filename_replacements:
        for fr in filename_replacements:
            search = fr.get('search', '')
            rep = fr.get('replace_value', '')
            if search and search in stem:
                stem = stem.replace(search, rep)

    base_name = f"{stem}_联动_{date_str}"
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 序号去重
    candidate = out_dir / f"{base_name}{suffix}"
    counter = 1
    while candidate.exists():
        candidate = out_dir / f"{base_name}_{counter}{suffix}"
        counter += 1
    return str(candidate)


# ─── 4. 主执行函数 ─────────────────────────────────────────────────────────────

def execute_linkage(instructions: list, main_doc_path: str,
                    data_source_path: str, project_save_dir: str) -> dict:
    """
    执行一组修改指令，产生新文件。

    instructions: 修改指令列表，每条 dict：
      {
        'instr_type':     'word_replace' | 'excel_write' | 'filename_field'
        'target_detail':  Word搜索文字（旧） / Excel单元格地址 / 文件名中被替换的字符串
        'source_type':    'fixed' | 'excel_cell' | 'word_search'
        'source_detail':  固定值 / Excel单元格地址 / Word关键词
        'enabled':        bool
      }

    main_doc_path:    被修改文档的路径
    data_source_path: 数据来源文档路径（可为 '' 表示不使用）
    project_save_dir: 项目根目录，输出到 project_save_dir/联动输出/

    返回: {'output_path': str|None, 'failed': [str], 'replaced_count': int}
    """
    result = {'output_path': None, 'failed': [], 'replaced_count': 0}

    if not main_doc_path or not Path(main_doc_path).exists():
        result['failed'].append(f"被修改文档不存在: {main_doc_path}")
        return result

    # 分离文件内容指令 和 文件名联动指令
    content_instrs = []
    filename_instrs = []
    for instr in instructions:
        if not instr.get('enabled', True):
            continue
        if instr.get('instr_type') == 'filename_field':
            filename_instrs.append(instr)
        else:
            content_instrs.append(instr)

    # 先读取所有数据源值（文件名联动也需要）
    def get_value(instr):
        stype = instr.get('source_type', 'fixed')
        sdetail = instr.get('source_detail', '')
        src_file = data_source_path if stype != 'fixed' else ''
        return read_value(stype, sdetail, src_file)

    # 构建文件名替换列表
    filename_replacements = []
    for instr in filename_instrs:
        val = get_value(instr)
        filename_replacements.append({
            'search': instr.get('target_detail', ''),
            'replace_value': val
        })

    # 生成输出路径
    out_dir = str(Path(project_save_dir) / '联动输出')
    output_path = build_output_path(main_doc_path, out_dir, filename_replacements)

    # 复制原文件到输出路径
    try:
        shutil.copy2(main_doc_path, output_path)
    except Exception as e:
        result['failed'].append(f"复制文件失败: {e}")
        return result

    # 执行内容修改指令
    ext = Path(output_path).suffix.lower()
    for instr in content_instrs:
        itype = instr.get('instr_type', 'word_replace')
        target_detail = instr.get('target_detail', '')
        try:
            val = get_value(instr)
            if itype == 'word_replace':
                ok = apply_word_replace(output_path, target_detail, val)
                if ok:
                    result['replaced_count'] += 1
                else:
                    result['failed'].append(f"未找到文字「{target_detail}」")
            elif itype == 'excel_write':
                apply_excel_write(output_path, target_detail, val)
                result['replaced_count'] += 1
        except Exception as e:
            result['failed'].append(f"指令「{target_detail}」执行失败: {e}")

    result['output_path'] = output_path
    return result


# ─── 5. PDF 导出（保留备用）─────────────────────────────────────────────────────

def export_to_pdf(file_path: str, output_path: str = None) -> str:
    """将 Word/Excel 文件导出为 PDF（需要安装 Office/WPS）"""
    src = Path(file_path).resolve()
    dst = Path(output_path).resolve() if output_path else src.with_suffix('.pdf')
    ext = src.suffix.lower()
    try:
        if ext in ('.docx', '.doc', '.wps'):
            return _word_to_pdf(str(src), str(dst))
        elif ext in ('.xlsx', '.xls', '.xlsm', '.et'):
            return _excel_to_pdf(str(src), str(dst))
    except Exception as e:
        print(f"[linkage] export_to_pdf error: {e}")
    return None


def _word_to_pdf(src: str, dst: str) -> str:
    import win32com.client
    word = win32com.client.Dispatch('Word.Application')
    word.Visible = False
    try:
        doc = word.Documents.Open(src)
        doc.SaveAs(dst, FileFormat=17)
        doc.Close()
        return dst
    finally:
        word.Quit()


def _excel_to_pdf(src: str, dst: str) -> str:
    import win32com.client
    xl = win32com.client.Dispatch('Excel.Application')
    xl.Visible = False
    try:
        wb = xl.Workbooks.Open(src)
        wb.ExportAsFixedFormat(0, dst)
        wb.Close(False)
        return dst
    finally:
        xl.Quit()
