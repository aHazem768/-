import streamlit as st
import pandas as pd
import re
from fpdf import FPDF
import pandas as pd
import streamlit as st
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import fonts
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle





# إعداد البيانات في شكل DataFrame
data1 = {
    "№": [""],
    "Виды работ": [""],
    "Ед. изм": [""],
    "Объем работ": [""],
}

data2 = {
    "№": [""],
    "Виды работ": [""],
    "Общий Объем работ": [""],
    "Ед. изм": [""],
    "Объем работ": [""],
    "Обоснование ЕНиР": [""],
    "Нвр (чел×ч)": [""],
    "Трудозатраты ручного труда (чел×ч)": [""],
    "Трудозатраты ручного труда (чел×см)": [""],
    "Нвр (маш×ч)": [""],
    "Затраты маш-го времени (маш×ч)": [""],
    "Затраты маш-го времени (маш×см)": [""],
    "Состав звена (Профессия)": [""],
    "Состав звена (nмаш)": [""],
    "Состав звена (nраб)": [""],
    "Строительные машины": [""],
}

# وحدات القياس المتاحة باللغة الروسية
units_of_measurement = ["м", "м²", "м³", "100 м", "1000м", "100 м²", "1000 м²", "100 м³", "1000 м³", "кг", "100 кг", "1000 кг", "т", "100 т", "1000т", "шт", "100 шт", "1000 шт", "1 Сетка", "100 Сетка"]

# تحويل البيانات إلى DataFrame
df1 = pd.DataFrame(data1)
df2 = pd.DataFrame(data2)

# تخزين البيانات في session_state إذا لم تكن موجودة بالفعل
if "df1" not in st.session_state:
    st.session_state.df1 = df1
if "df2" not in st.session_state:
    st.session_state.df2 = df2

# استخدام Checkboxes لاختيار الجداول
show_table1 = st.sidebar.checkbox("Ведомость объемов работ")
show_table2 = st.sidebar.checkbox("Показать таблицу 2")

# وظيفة لاستخراج القيمة الرقمية من النص (مثل "100 м²" أو "10 т")
def extract_numeric_value(unit_text):
    try:
        match = re.search(r"([\d.]+)", unit_text)
        if match:
            return float(match.group(1))
        else:
            return 1.0
    except:
        return 1.0

# حفظ الجدول كـ PDF باستخدام خط يدعم Unicode (DejaVu)
def save_table_as_pdf(df):
    pdf = FPDF(orientation='L')  # تغيير الاتجاه إلى أفقي (Landscape)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # تأكد من المسار الصحيح للخط
    pdf.add_font('DejaVu', '', 'DejaVuSansMono-Oblique.ttf', uni=True)  # استخدم المسار الصحيح إذا لزم الأمر
    pdf.set_font("DejaVu", size=12)

    # تخصيص عرض الأعمدة
    col_widths = [15, 205, 30, 30]  # العمود الأول أصغر (20) والثاني أكبر (120) والآخرين 40

    # طباعة رأس الجدول
    for i, col in enumerate(df.columns):
        pdf.cell(col_widths[i], 20, col, border=1, align='C')
    pdf.ln()

    # طباعة بيانات الجدول
    for i, row in df.iterrows():
        for j, value in enumerate(row):
            pdf.cell(col_widths[j], 10, str(value), border=1, align='C')
        pdf.ln()

    # حفظ الملف بصيغة PDF
    pdf_output = "Ведомость объемов работ.pdf"
    pdf.output(pdf_output)
    return pdf_output

# عرض الجدول الأول إذا تم تحديده
if show_table1:
    st.title("Ведомость объемов работ")
    st.write("Вы можете редактировать данные или управлять таблицей.")
    
    # أزرار إضافة وحذف الصفوف
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Добавить строку"):
            new_row = {col: "" for col in st.session_state.df1.columns}
            new_row_df = pd.DataFrame([new_row])
            st.session_state.df1 = pd.concat([st.session_state.df1, new_row_df], ignore_index=True)
            st.success("Добавлена новая строка.")
    with col2:
        if st.button("Удалить строку"):
            if len(st.session_state.df1) > 0:
                row_to_delete = st.selectbox(
                    "Выберите строку для удаления",
                    list(range(len(st.session_state.df1))),
                    format_func=lambda x: f"Строка {x + 1}",
                )
                if row_to_delete is not None:
                    st.session_state.df1 = st.session_state.df1.drop(row_to_delete, axis=0).reset_index(drop=True)
                    st.success(f"Удалена строка {row_to_delete + 1}")
            else:
                st.warning("Нет строк для удаления.")
    
    edited_data1 = []

    html_table1 = "<table style='width:100%; border-collapse: collapse;'>"
    html_table1 += "<thead><tr style='background-color: #f2f2f2;'>"
    for col in st.session_state.df1.columns:
        html_table1 += f"<th style='border: 1px solid #ddd; padding: 8px;'>{col}</th>"
    html_table1 += "</tr></thead>"

    for i, row in st.session_state.df1.iterrows():
        html_table1 += "<tr>"
        is_enabled = st.checkbox(f"Редактировать строку {i + 1}", key=f"edit_row_{i}")
        row_data = {}

        for col in st.session_state.df1.columns:
            if col == "Ед. изм" and is_enabled:
                row_data[col] = st.selectbox(
                    f"{col} (Строка {i + 1})",
                    [""] + units_of_measurement,
                    index=([""] + units_of_measurement).index(row[col]) if row[col] in units_of_measurement else 0,
                    key=f"{col}_{i}_selectbox",
                )
            elif is_enabled:
                row_data[col] = st.text_input(f"{col} (Строка {i + 1})", value=row[col], key=f"{col}_{i}_input")
            else:
                row_data[col] = row[col]

            html_table1 += f"<td style='border: 1px solid #ddd; padding: 8px;'>{row_data[col]}</td>"
        html_table1 += "</tr>"
        edited_data1.append(row_data)

    html_table1 += "</table>"
    st.session_state.df1 = pd.DataFrame(edited_data1)
    st.markdown(html_table1, unsafe_allow_html=True)

    # if st.sidebar.checkbox("Сохранить таблицу в Excel"):
    #     file_path1 = "Рабочая_таблица1.xlsx"
    #     st.session_state.df1.to_excel(file_path1, index=False)
    #     with open(file_path1, "rb") as file:
    #         st.download_button(
    #             label="Скачать Excel файл",
    #             data=file,
    #             file_name=file_path1,
    #             mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    #         )
    
    if st.sidebar.button("Сохранить таблицу в PDF"):
        pdf_file = save_table_as_pdf(st.session_state.df1)
        with open(pdf_file, "rb") as file:
            st.download_button(
                label="Скачать PDF файл",
                data=file,
                file_name=pdf_file,
                mime="application/pdf",
            )





# دالة لتحميل الخط وتسجيله
def register_font():
    font_path = "DejaVuSerif-Italic.ttf"  # تأكد من أن الخط في هذا المسار
    pdfmetrics.registerFont(TTFont('DejaVuSerif-Italic', font_path))  # استخدام TTFont هنا

# دالة لتوليد PDF
def generate_pdf(data, file_name, col_widths):
    # تحميل الخط
    register_font()

    # تحديد أبعاد الصفحة بناءً على عدد الأعمدة والصفوف
    num_columns = len(data.columns)
    num_rows = len(data)

    # تحديد حجم الورقة بناءً على عدد الأعمدة (بزيادة هوامش لتجنب القطع)
    page_width = 150 * (num_columns + 2)  # 72 نقطة لكل بوصة، نضيف بعض الهوامش
    page_height = 150 * (num_rows + 2)  # نضيف بعض الهوامش للصفوف

    # تحديد الحجم الأدنى للصفحة إذا كان الجدول أكبر من المساحة المتاحة
    page_width = max(page_width, 2000)  # الحد الأدنى للعرض
    page_height = max(page_height, 900)  # الحد الأدنى للطول

    # تحديد إعدادات الصفحة
    pdf = SimpleDocTemplate(file_name, pagesize=(page_width, page_height))
    elements = []
    
    # إعداد تنسيق الجدول
    data_list = [data.columns.tolist()] + data.values.tolist()

    # إنشاء الجدول مع تخصيص عرض الأعمدة
    table = Table(data_list, colWidths=col_widths)  # استخدام col_widths المحددة

    # إعدادات التنسيق (أبعاد الخلايا، الحدود، الألوان)
    table_style = TableStyle([ 
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),  # خلفية العناوين رمادية
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),  # نص العناوين أبيض
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),  # محاذاة النصوص في المنتصف
        ('FONTNAME', (0, 0), (-1, 0), 'DejaVuSerif-Italic'),  # استخدام الخط DejaVuSerif-Italic للعناوين
        ('FONTNAME', (0, 1), (-1, -1), 'DejaVuSerif-Italic'),  # استخدام نفس الخط للبيانات
        ('FONTSIZE', (0, 0), (-1, 0), 10),  # حجم الخط للعناوين
        ('FONTSIZE', (0, 1), (-1, -1), 8),  # حجم الخط للبيانات
        ('BOTTOMPADDING', (0, 0), (-1, 0), 25),  # إضافة حشوة في الأسفل للعناوين
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),  # خلفية الخلايا بيضاء
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),  # إضافة شبكة حول الجدول
        ('WORDWRAP', (0, 0), (-1, -1), True),  # تمكين تقسيم الكلمات داخل الخلايا
        ('MAXIMUM', (0, 0), (-1, -1), 40),  # تحديد الحد الأقصى من ارتفاع الخلايا
    ])
    
    table.setStyle(table_style)
    
    # إضافة الجدول إلى الملف
    elements.append(table)
    
    # حفظ الملف PDF
    pdf.build(elements)

# عرض الجدول الثاني إذا تم تحديده
if show_table2:
    st.title("Рабочая таблица 2")
    st.write("Вы можете редактировать данные или управлять таблицей.")
    
    # أزرار إضافة وحذف الصفوف
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Добавить строку 2"):
            new_row2 = {col: "" for col in st.session_state.df2.columns}
            new_row_df2 = pd.DataFrame([new_row2])
            st.session_state.df2 = pd.concat([st.session_state.df2, new_row_df2], ignore_index=True)
            st.success("Добавлена новая строка во второй таблице.")
    with col2:
        if st.button("Удалить строку 2"):
            if len(st.session_state.df2) > 0:
                row_to_delete2 = st.selectbox(
                    "Выберите строку для удаления во второй таблице",
                    list(range(len(st.session_state.df2))),
                    format_func=lambda x: f"Строка {x + 1}",
                )
                if row_to_delete2 is not None:
                    st.session_state.df2 = st.session_state.df2.drop(row_to_delete2, axis=0).reset_index(drop=True)
                    st.success(f"Удалена строка {row_to_delete2 + 1} во второй таблице")
            else:
                st.warning("Нет строк для удаления во второй таблице.")
    
    edited_data2 = []
    html_table2 = "<table style='width:100%; border-collapse: collapse;'>"
    html_table2 += "<thead><tr style='background-color: #f2f2f2;'>"
    for col in st.session_state.df2.columns:
        html_table2 += f"<th style='border: 1px solid #ddd; padding: 8px; font-size: 16px;'>{col}</th>"
    html_table2 += "</tr></thead>"

    for i, row in st.session_state.df2.iterrows():
        html_table2 += "<tr>"
        is_enabled2 = st.checkbox(f"Редактировать строку {i + 1} во втором", key=f"edit_row2_{i}")
        row_data2 = {}

        for col in st.session_state.df2.columns:
            if col == "Ед. изм" and is_enabled2:
                row_data2[col] = st.selectbox(
                    f"{col} (Строка {i + 1})",
                    [""] + units_of_measurement,
                    index=([""] + units_of_measurement).index(row[col]) if row[col] in units_of_measurement else 0,
                    key=f"{col}_{i}_selectbox2",
                )
            elif is_enabled2 and col in ["Общий Объем работ", "Ед. изм"]:
                row_data2[col] = st.text_input(f"{col} (Строка {i + 1})", value=row[col], key=f"{col}_{i}_input2")
            elif col == "Объем работ":
                try:
                    total_volume = float(row_data2.get("Общий Объем работ", row["Общий Объем работ"]) or 0)
                    unit_text = row_data2.get("Ед. изм", row["Ед. изм"]) or "1"
                    unit_value = extract_numeric_value(unit_text)
                    row_data2[col] = round(total_volume / unit_value, 3) if unit_value != 0 else "Ошибка!"
                except ValueError:
                    row_data2[col] = "Ошибка!"
            elif col == "Трудозатраты ручного труда (чел×ч)":
                try:
                    volume_work = float(row.get("Объем работ", 0) or 0)
                    nvr_value = float(row.get("Нвр (чел×ч)", 0) or 0)
                    row_data2[col] = round(volume_work * nvr_value, 3)
                except ValueError:
                    row_data2[col] = "Ошибка!"
            elif col == "Трудозатраты ручного труда (чел×см)":
                try:
                    row_data2[col] = round(row_data2.get("Трудозатраты ручного труда (чел×ч)", 0) / 8, 3)
                except ValueError:
                    row_data2[col] = "Ошибка!"
            elif col == "Затраты маш-го времени (маш×ч)":
                try:
                    volume_work = float(row_data2.get("Объем работ", row["Объем работ"]) or 0)
                    machine_time = float(row_data2.get("Нвр (маш×ч)", row["Нвр (маш×ч)"]) or 0)
                    row_data2["Затраты маш-го времени (маш×ч)"] = round(volume_work * machine_time, 3)
                except ValueError:
                    row_data2["Затраты маш-го времени (маш×ч)"] = "Ошибка!"
            elif col == "Затраты маш-го времени (маш×см)":
                try:
                    machine_time_result = float(row_data2.get("Затраты маш-го времени (маш×ч)", 0) or 0)
                    row_data2["Затраты маш-го времени (маш×см)"] = round(machine_time_result / 8, 3)
                except ValueError:
                    row_data2["Затраты маш-го времени (маш×см)"] = "Ошибка!"
            elif is_enabled2:
                row_data2[col] = st.text_input(f"{col} (Строка {i + 1})", value=row[col], key=f"{col}_{i}_input2")
            else:
                row_data2[col] = row[col]

            html_table2 += f"<td style='border: 1px solid #ddd; padding: 8px; font-size: 16px; text-align: center;'>{row_data2[col]}</td>"

        html_table2 += "</tr>"
        edited_data2.append(row_data2)

    html_table2 += "</table>"
    st.session_state.df2 = pd.DataFrame(edited_data2)
    st.markdown(html_table2, unsafe_allow_html=True)

    # تخصيص عرض الأعمدة لكل عمود
    col_widths = [25, 300, 150, 50, 100, 110, 100, 240, 240, 100, 220, 250, 150, 180, 180, 140]  # مثال على تخصيص عرض الأعمدة

    # زر لتصدير الجدول إلى PDF
    if st.button("Сохранить вторую таблицу в PDF"):
        file_name = "Рабочая_таблица2.pdf"
        generate_pdf(st.session_state.df2, file_name, col_widths)
        
        with open(file_name, "rb") as file:
            st.download_button(
                label="Скачать PDF файл",
                data=file,
                file_name=file_name,
                mime="application/pdf",
            )  










# آلة حاسبة ضمن الشريط الجانبي
st.sidebar.title("Калькулятор")
calculator_option = st.sidebar.selectbox("Выберите калькулятор", ["Отключить", "Калькулятор"])

if calculator_option == "Калькулятор":
    st.sidebar.header("Выберите операцию")

    # القيم المدخلة
    num1 = st.sidebar.number_input("Введите первое число", value=0.0)
    num2 = st.sidebar.number_input("Введите второе число", value=0.0)

    # قائمة العمليات الحسابية
    operation = st.sidebar.selectbox(
        "Выберите операцию",
        ["Сложение", "Вычитание", "Умножение", "Деление"]
    )

    # تنفيذ العملية بناءً على الاختيار
    if operation == "Сложение":
        result = num1 + num2
    elif operation == "Вычитание":
        result = num1 - num2
    elif operation == "Умножение":
        result = num1 * num2
    elif operation == "Деление":
        if num2 != 0:
            result = num1 / num2
        else:
            result = "Ошибка! На ноль делить нельзя."

    # عرض النتيجة في الشريط الجانبي
    st.sidebar.write(f"Результат: {result}")






# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# --------------------------------------------------------------------------------------------------------------------------------------------------------------------
# -----------------------------------------------------------------------------------------------------------------------------------------------------------------
# -------------------------------------------------------------------------------------------------------------------------------------------------------------------
# -------------------------------------------------------------------------------------------------------------------------------------------------------------------


import streamlit as st
import pandas as pd
from fpdf import FPDF
import tempfile
import os

# الشريط الجانبي
st.sidebar.title("Спецификация ")

# إضافة سؤال كم عدد القواعد لديك
num_foundations = st.sidebar.number_input("Сколько у вас типов фундамента? (Тип 2)", min_value=1, max_value=10, value=1)

# إضافة زر جديد في الشريط الجانبي باسم "Расчет фундамента"
foundation_calculation = st.sidebar.selectbox("Расчет фундамента", options=["Выберите тип расчета", "Плитный фундаменты", "Тип 2", "Тип 3"])

# إذا تم اختيار "Тип 2"، عرض الصورتين في الواجهة مع حقول الإدخال أسفلهم
if foundation_calculation == "Тип 2":
    st.subheader("Вид фундамента")
    
    # عرض الصور جنبًا إلى جنب مع تصغير الحجم
# عرض الصور جنبًا إلى جنب مع استخدام use_container_width بدلاً من use_column_width
    col1, col2 = st.columns(2)  # تقسيم الشاشة إلى عمودين
    with col1:
        st.image("Фундамента 1.png", caption="РИС 1", use_container_width=True)  # استبدال use_column_width بـ use_container_width
        with col2:
            st.image("Фундамента 2.png", caption="РИС 2", use_container_width=True)  # استبدال use_column_width بـ use_container_width


    # قائمة لتخزين حجم القواعد
    total_volume = 0  # لتخزين الحجم الإجمالي

    # إضافة حقول الإدخال للطول والعرض والارتفاع لكل قاعدة حسب العدد المدخل
    for i in range(num_foundations):
        st.subheader(f"Введите размеры ступен {i + 1}:")
        length_kalon = st.text_input(f"Длина (мм) ступен {i + 1}:")
        width_kalon = st.text_input(f"Ширина (мм) ступен {i + 1}:")
        height_kalon = st.text_input(f"Высота (мм) ступен {i + 1}:")
        
        # التحقق من وجود القيم وحساب الحجم
        if length_kalon and width_kalon and height_kalon:
            try:
                length_kalon = float(length_kalon) / 1000  # تحويل الطول من ميليمتر إلى متر
                width_kalon = float(width_kalon) / 1000  # تحويل العرض من ميليمتر إلى متر
                height_kalon = float(height_kalon) / 1000  # تحويل الارتفاع من ميليمتر إلى متر
                
                # حساب الحجم
                volume_kalon = length_kalon * width_kalon * height_kalon
                total_volume += volume_kalon  # إضافة الحجم إلى الإجمالي
                
                # عرض النتائج في جدول
                result_data = {
                    "Параметр": ["Длина (м)", "Ширина (м)", "Высота (м)", "Объем (м³)"],
                    "Значение": [length_kalon, width_kalon, height_kalon, volume_kalon]
                }
                result_df = pd.DataFrame(result_data)
                st.table(result_df)
            except ValueError:
                st.error("Введите правильные числовые значения.")
    
    # عرض الحجم الإجمالي في جدول منفصل
    st.subheader("Общий объем всех ступена")
    total_volume_df = pd.DataFrame({
        "Параметр": ["Общий объем (м³)"],
        "Значение": [total_volume]
    })
    st.table(total_volume_df)

# إضافة زر جديد في الشريط الجانبي باسم "Плитный фундаменты"
if foundation_calculation == "Плитный фундаменты":
    st.subheader("Введите размеры фундамента")
    
    # خانات الإدخال للطول والعرض والارتفاع
    length = st.text_input("Длина (мм):")
    width = st.text_input("Ширина (мм):")
    height = st.text_input("Высота (мм):")
    
    # التحقق من أن جميع الحقول تحتوي على قيم
    if length and width and height:
        length = float(length) / 1000  # تحويل الطول من ميليمتر إلى متر
        width = float(width) / 1000  # تحويل العرض من ميليمتر إلى متر
        height = float(height) / 1000  # تحويل الارتفاع من ميليمتر إلى متر

        # حساب الحجم بالمتر المكعب
        volume = length * width * height
        
        st.write(f"Длина: {length} м")
        st.write(f"Ширина: {width} м")
        st.write(f"Высота: {height} м")
        st.write(f"Объем фундамента: {volume} м³")

        # إنشاء جدول يحتوي على العمودين "حجم" و "قيمة العملية"
        volume_data = {
            "Параметр": ["Объем фундамента (м³)"],
            "Значение": [volume]
        }
        volume_df = pd.DataFrame(volume_data)
        st.table(volume_df)

# تعريف أسماء الأعمدة خارج الشروط
columns = [
    "Марка", "Диаметр арматуры, мм", "Шаг стержней, мм", "Длина стержня, мм",
    "Количество стержней", "Масса 1 п.м., кг", "Масса одной сетки, кг",
    "Количество сеток", "Всего на 1 фундамент, кг", "Кол,шт", "Масса, т"
]

# إضافة عمود ترقيم الصفوف إلى الأعمدة
columns_with_index = ["№"] + columns  # إضافة العمود "№" أولاً

# إنشاء DataFrame فارغ مع أسماء الأعمدة فقط
if 'data' not in st.session_state:
    st.session_state.data = pd.DataFrame(columns=columns_with_index)

# دالة لتحويل DataFrame إلى جدول HTML مع تنسيق لصف العناوين
def df_to_html(df):
    html = df.to_html(index=False, escape=False)
    # تعديل تنسيق صف العناوين ليكون باللون الرمادي الفاتح
    html = html.replace(
        '<thead>',
        '<thead style="background-color: #D3D3D3;">'  # إضافة اللون الرمادي الفاتح
    )
    return html

# إضافة عمود الترقيم التلقائي للصفوف
def add_row_number(df):
    df["№"] = range(1, len(df) + 1)  # إضافة الأرقام التلقائية في العمود "№"
    return df[columns_with_index]  # التأكد من ترتيب الأعمدة كما هو مطلوب

# دالة لتصدير DataFrame إلى PDF مع تعديل عرض الأعمدة
def export_to_pdf(df):
    # تحقق من أن DataFrame يحتوي على بيانات
    if df.empty:
        return None  # إعادة None إذا كان الجدول فارغًا بدلاً من رفع استثناء

    pdf = FPDF()
    # إضافة صفحة بتنسيق أفقي (landscape)
    pdf.add_page(orientation='L')

    # تحميل الخط DejaVuSansMono-Oblique
    pdf.add_font("DejaVu", "", "DejaVuSansMono-Oblique.ttf", uni=True)
    pdf.set_font("DejaVu", size=10)  # استخدم الخط الذي تم تحميله

    # تحديد عرض الأعمدة يدويًا
    col_widths = [12] + [15, 20, 20, 20, 20, 20, 20, 20, 20, 20, 20]  # عرض الأعمدة (تخصيص حسب حاجتك)
    
    # التأكد من تطابق عدد الأعمدة مع عدد القيم في col_widths
    if len(df.columns) != len(col_widths):
        raise ValueError(f"عدد الأعمدة ({len(df.columns)}) لا يتوافق مع عدد قيم العرض ({len(col_widths)})")
    
    # إضافة العناوين
    for i, col in enumerate(df.columns):
        pdf.cell(col_widths[i], 10, col, border=1, align='C')  # إضافة العناوين مع التحكم في العرض
    pdf.ln()

    # إضافة البيانات
    for row in df.values:
        for i, val in enumerate(row):
            pdf.cell(col_widths[i], 10, str(val), border=1, align='C')  # إضافة البيانات مع التحكم في العرض
        pdf.ln()

    # إنشاء ملف PDF مؤقت
    tmp_pdf_path = tempfile.mktemp(suffix=".pdf")
    pdf.output(tmp_pdf_path)  # حفظ الـ PDF في الملف المؤقت
    return tmp_pdf_path

# عرض المعلومات فقط عند اختيار الزر من الشريط الجانبي
show_table1 = st.sidebar.checkbox("Спецификация арматурных")  # الزر الذي يتحكم في عرض المعلومات

if show_table1:
    # إنشاء DataFrame جديد لعرض التوضيحات في جدول
    explanation_data = {
        "Символ": ["М", "Д", "Ш", "Д", "К", "М", "М", "К", "В", "К", "М"],
        "Пояснение": [
            "Марка", 
            "Диаметр арматуры, мм", 
            "Шаг стержней, мм", 
            "Длина стержня, мм", 
            "Количество стержней", 
            "Масса 1 п.м., кг", 
            "Масса одной сетки, кг", 
            "Количество сеток", 
            "Всего на 1 фундамент, кг", 
            "Кол,шт", 
            "Масса, т"
        ]
    }
    
    explanation_df = pd.DataFrame(explanation_data)
    
    st.title("Таблица с пояснениями к символам")
    # عرض الجدول
    st.table(explanation_df)

    st.title("Спецификация арматурных сеток одного фундамента")
    st.write("Вы можете редактировать данные или управлять таблицей.")

    # إضافة زر إضافة صف وحذف صف في الأعلى
    col1, col2 = st.columns([1, 1])  # تخصيص الأعمدة بنفس العرض

    # زر إضافة صف في العمود الأول
    with col1:
        st.header("Добавить новый ряд")
        new_row = {col: "" for col in columns}  # إعداد الصف الجديد بحيث تكون جميع القيم فارغة

        if st.button("Добавить строку", key="add_button"):
            # إضافة صف فارغ دائمًا
            st.session_state.data = pd.concat([st.session_state.data, pd.DataFrame([new_row])], ignore_index=True)
            st.success("Строка добавлена успешно!")

    # زر حذف صف في العمود الثاني
    with col2:
        st.header("Удалить строку")
        if not st.session_state.data.empty:  # التحقق من أن الجدول غير فارغ
            index_to_remove = st.number_input("Введите индекс строки для удаления", 
                                              min_value=0, max_value=len(st.session_state.data)-1, step=1, key="remove_index")
            if st.button("Удалить строку", key="remove_button"):
                st.session_state.data = st.session_state.data.drop(index_to_remove, axis=0).reset_index(drop=True)
                st.success("Строка удалена успешно!")
        else:
            st.warning("Таблица пуста. Удалять нечего!")

    # عرض الجدول باستخدام HTML
    st.markdown(df_to_html(add_row_number(st.session_state.data)), unsafe_allow_html=True)

    # قسم لتعديل الصفوف
    st.header("Редактировать строку")
    if not st.session_state.data.empty:
        # استخدام selectbox لاختيار رقم الصف للتعديل
        row_index = st.selectbox("Выберите номер строки для редактирования", 
                                 options=list(range(1, len(st.session_state.data) + 1)))
        
        # الحصول على الصف المحدد وتوفير حقول إدخال لتعديل قيمه
        selected_row = st.session_state.data.iloc[row_index - 1]
        
        updated_values = {}
        for col in columns:
            updated_values[col] = st.text_input(f"- {col}", value=selected_row[col])
        
        if st.button("Сохранить изменения", key="save_button"):
            # تحديث القيم في DataFrame بعد التعديل
            st.session_state.data.loc[row_index - 1, columns] = updated_values.values()
            st.success("Данные строки успешно обновлены!")
    else:
        st.warning("Таблица пуста. Нет строк для редактирования!")

    # زر لتصدير الجدول إلى PDF
    pdf_file = export_to_pdf(st.session_state.data)
    
    if pdf_file:  # تحقق إذا كان هناك ملف PDF
        # زر تحميل الملف PDF
        with open(pdf_file, "rb") as f:
            st.download_button(
                label="Скачать PDF",
                data=f,
                file_name="specification.pdf",
                mime="application/pdf"
            )

        # حذف الملف المؤقت بعد انتهاء الاستخدام
        os.remove(pdf_file)
    else:
        st.warning("Таблица пуста. Невозможно создать PDF без данных!")





