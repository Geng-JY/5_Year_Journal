import streamlit as st
import fitz
import pandas as pd
import os
from io import BytesIO

# --- 1. 核心处理函数 ---
def process_pdf_logic(pdf_template_path, excel_file, font_path):
    # 读取 Excel
    try:
        df = pd.read_excel(excel_file)
        if 'Pages' not in df.columns or 'Quotes' not in df.columns:
            return None, "Excel 格式错误：请确保包含 'Pages' 和 'Quotes' 列。"
        quotes_dict = dict(zip(df['Pages'], df['Quotes']))
    except Exception as e:
        return None, f"读取 Excel 失败: {e}"

    # 打开 PDF
    doc = fitz.open(pdf_template_path)
    my_font_name = "f1"

    for page_index, page in enumerate(doc):
        if page_index not in quotes_dict:
            continue
        
        current_quote = str(quotes_dict[page_index])
        p_width = page.rect.width
        p_height = page.rect.height
        page_center_x = p_width / 2
        
        page.insert_font(fontname=my_font_name, fontfile=font_path)
        text_instances = page.search_for("#TEXT#")
        
        for inst in text_instances:
            # 智能旋转判断
            inst_center_x = (inst.x0 + inst.x1) / 2
            applied_rotation = 270 if inst_center_x > page_center_x else 90

            # 创建纵向长文本框
            new_rect = fitz.Rect(inst.x0 - 5, 10, inst.x1 + 5, p_height - 10)

            # 替换内容
            page.draw_rect(inst, color=(1, 1, 1), fill=(1, 1, 1))
            page.insert_textbox(
                new_rect, current_quote,
                fontsize=8, fontname=my_font_name,
                align=1, rotate=applied_rotation, color=(0, 0, 0)
            )

    # 将处理后的 PDF 保存到内存流中，方便下载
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