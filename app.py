import streamlit as st
import fitz
import pandas as pd
import os
from io import BytesIO

# --- 1. 核心处理函数 ---
def process_pdf_logic(pdf_template_path, excel_file, font_path):
    # 1. 读取 Excel 所有的语录到一个列表里
    try:
        df = pd.read_excel(excel_file)
        if 'Quotes' not in df.columns:
            return None, "Excel 格式错误：未找到 'Quotes' 列。"
        
        # 将语录按顺序转为列表
        quotes_list = df['Quotes'].astype(str).tolist()
        print(f"成功读取 {len(quotes_list)} 条语录。")
    except Exception as e:
        return None, f"读取 Excel 失败: {e}"

    # 2. 打开 PDF
    doc = fitz.open(pdf_template_path)
    my_font_name = "f1"
    
    # --- 关键：定义语录指针 (Pointer) ---
    quote_ptr = 0  

    for page in doc:
        # 如果语录已经用完了，就停止处理剩下的页面
        if quote_ptr >= len(quotes_list):
            break

        # 检查当前页是否有占位符
        text_instances = page.search_for("#TEXT#")
        
        # 情况 A: 如果没有占位符，说明是空白页，直接跳过，quote_ptr 不增加
        if not text_instances:
            print(f"页面 {page.number} 是空白页，跳过。")
            continue
        
        # 情况 B: 找到了占位符，使用当前的语录，并让指针指向下一个语录
        current_quote = quotes_list[quote_ptr]
        
        # --- 以下是正常的填充逻辑 ---
        p_width = page.rect.width
        p_height = page.rect.height
        page_center_x = p_width / 2
        page.insert_font(fontname=my_font_name, fontfile=font_path)

        for inst in text_instances:
            inst_center_x = (inst.x0 + inst.x1) / 2
            applied_rotation = 270 if inst_center_x > page_center_x else 90
            new_rect = fitz.Rect(inst.x0 - 5, 10, inst.x1 + 5, p_height - 10)

            page.draw_rect(inst, color=(1, 1, 1), fill=(1, 1, 1))
            page.insert_textbox(
                new_rect, current_quote,
                fontsize=8, fontname=my_font_name,
                align=1, rotate=applied_rotation, color=(0, 0, 0)
            )
        
        # 这一页处理完了，指针才往后移一位
        quote_ptr += 1

    output_stream = BytesIO()
    doc.save(output_stream)
    doc.close()
    return output_stream.getvalue(), "成功"

# --- 2. Streamlit 网页布局 ---
st.set_page_config(page_title="五年 - 日记生成器", layout="centered")

st.title("📖 五年日记内页自动生成器")
st.write("选择尺寸，上传 Excel，一键生成属于你的定制日记页。")

# 选项配置
size_option = st.selectbox(
    "1. 选择您的手帐尺寸",
    #["A6 personal", "A5", "A5 slim", "A6"]
    ["A6 personal",  "A6"]
)

# 映射文件名 (请确保这些文件在你的服务器目录下)
pdf_map = {
    "A6 personal": "template_personal.pdf",
    #"A5": "template_a5.pdf",
   # "A5 slim": "template_a5slim.pdf",
    "A6": "template_a6.pdf"
}

uploaded_excel = st.file_uploader("2. 上传 Excel 文件 (包含 Pages 和 Quotes 列)", type=["xlsx"])

# 字体路径配置 (根据你的实际存放位置修改)
FONT_PATH = "HarmonyOS_Sans_SC_Bold.ttf" 

if st.button("🚀 开始生成"):
    if uploaded_excel is not None:
        template_file = pdf_map.get(size_option)
        
        if not os.path.exists(template_file):
            st.error(f"找不到对应的模板文件: {template_file}")
        else:
            with st.spinner("正在魔法生成中..."):
                result_pdf, msg = process_pdf_logic(template_file, uploaded_excel, FONT_PATH)
                
                if result_pdf:
                    st.success("🎉 生成成功！")
                    st.download_button(
                        label="📥 点击下载生成的 PDF",
                        data=result_pdf,
                        file_name=f"五年日记_{size_option}_已替换.pdf",
                        mime="application/pdf"
                    )
                else:
                    st.error(msg)
    else:
        st.warning("请先上传 Excel 文件哦！")

st.info("💡 提示：Excel 里的 Pages 请从 0 开始计数（0代表第一页）。")