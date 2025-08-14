import os
import time
import base64
import pythoncom
import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
from scipy.interpolate import interp1d
from comtypes.client import CreateObject
import streamlit as st
import pandas as pd
import numpy as np
from st_aggrid import AgGrid, GridOptionsBuilder, DataReturnMode, GridUpdateMode
from scipy.interpolate import interp1d
import streamlit as st
import io
# -------------------------------------
# إعداد صفحة Streamlit
st.set_page_config(page_title="Металлическая конструкция", layout="centered")

# -------------------------------------
# Sidebar: Заголовок и лого
st.sidebar.markdown(
    """
    <h2 style='text-align: center; color: #4CAF50;'>Металлическая конструкция</h2>
    """, unsafe_allow_html=True
)
logo_path = "trans_bg.png"
st.sidebar.image(logo_path, use_column_width=True)



# _________________________________________________________________________________________________________________
# _________________________________________________________________________________________________________________
# _________________________________________________________________________________________________________________
# -------------------------------------
# Загрузка и отображение произвольного Excel файла
# -------------------------------------
# زال هذه السطر الموجود عند نهاية الكود (احذفه)
# st.set_page_config(page_title="عرض ملف Excel", layout="centered")

st.sidebar.title("📁 خيارات التحميل")
# زر اختيار إظهار زر رفع الملف
show_upload = st.sidebar.checkbox("Расчет фермы (из два уголка)")

if show_upload:
    uploaded_excel = st.sidebar.file_uploader("Загрузить файл РСУ .Excel", type=["xlsx"])
    if uploaded_excel is not None:
        st.title("📊 РСУ в стержнях")
        import pandas as pd
        # df = pd.read_excel(uploaded_excel)
        # st.dataframe(df)
else:
    st.sidebar.info("فعّل الخيار أعلاه لرفع ملف Excel")


interp_data = {
    "lambda_bar": [0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6, 2.8, 3.0,
                   3.2, 3.4, 3.6, 3.8, 4.0, 4.2, 4.4, 4.6, 4.8, 5.0, 5.2, 5.4, 5.6, 5.8,
                   6.0, 6.2, 6.4, 6.6, 6.8, 7.0, 7.2, 7.4, 7.6, 7.8, 8.0, 8.5, 9.0, 9.5, 10.0],
    "phi_coeff": [984, 956, 929, 901, 872, 842, 811, 778, 744, 709, 672, 635, 598, 562,
                  527, 493, 460, 430, 402, 375, 351, 329, 308, 289, 271, 255, 241, 226,
                  211, 198, 186, 174, 164, 155, 147, 139, 132, 125, 119, 105, 94, 84, 76]
}

interp_df = pd.DataFrame(interp_data)
phi_interp_func = interp1d(
    interp_df["lambda_bar"], interp_df["phi_coeff"],
    kind='linear', fill_value="extrapolate"
)

def format_arabic_number(num, decimals=3):
    try:
        formatted = f"{num:,.{decimals}f}"
        formatted = formatted.replace(",", "X").replace(".", ",").replace("X", ".")
        return formatted
    except:
        return str(num)

def calculate_phi(row):
    if row["نوع الإجهاد"] == "Сжатие":
        try:
            λ_bar = float(row["λ̅"])
            phi_val = phi_interp_func(λ_bar)
            phi_val_scaled = float(phi_val) / 1000
            return round(phi_val_scaled, 4)
        except:
            return "-"
    else:
        return "-"

def calculate_A_tr(row):
    try:
        N_value = row.get("N(кН)", None)
        if N_value is None:
            N_value = row.iloc[3]
        N = abs(float(N_value))

        Ry = float(row.get("Ry", 0))
        gamma_c = float(row.get("γc", 1))

        if row["نوع الإجهاد"] == "Сжатие":
            phi = row.get("𝜑", None)
            if phi in [None, "-", "", 0]:
                return "-"
            if isinstance(phi, str):
                phi = float(phi.replace(',', '.'))
            Ry_div = Ry / 10  
            area_mm2 = (N * 1000) / (phi * Ry_div * gamma_c)
            area_cm2 = area_mm2 / 100  
            area_cm2 = area_cm2 / 10  
        elif row["نوع الإجهاد"] == "Растяжение":
            area_mm2 = (N * 1000) / (Ry * gamma_c)
            area_cm2 = area_mm2 / 100
        else:
            return "-"

        return format_arabic_number(area_cm2, 3)
    except:
        return "-"

def calculate_thickness(row, n_col_name):
    try:
        N_value = row.get(n_col_name, None)
        if N_value is None:
            return "-"
        N = abs(float(N_value))  # 👈 تحويل الرقم إلى قيمة موجبة
        if N <= 250:
            return 8
        elif 251 <= N <= 450:
            return 10
        elif 451 <= N <= 800:
            return 12
        elif 801 <= N <= 1200:
            return 14
        else:
            return "-"
    except:
        return "-"


if uploaded_excel is not None:
    try:
        df_excel = pd.read_excel(uploaded_excel)
        st.success("✅ تم تحميل الملف بنجاح!")

        st.dataframe(df_excel)

        cols_to_keep = [0, 6]
        cols_to_keep = [i for i in cols_to_keep if i < len(df_excel.columns)]

        df_filtered = df_excel.iloc[:, cols_to_keep]
        df_filtered = df_filtered.fillna(0)
        df_filtered.iloc[:, 1:] = df_filtered.iloc[:, 1:].apply(pd.to_numeric, errors='coerce').fillna(0)

        target_col = df_filtered.columns[1]
        df_filtered["abs_val"] = df_filtered[target_col].abs()
        idx_max = df_filtered.groupby(df_filtered.columns[0])["abs_val"].idxmax()
        df_final = df_filtered.loc[idx_max].reset_index(drop=True)
        df_final.drop(columns=["abs_val"], inplace=True)
        # st.dataframe(df_final)

        element_names = [
            "Нижний пояс",
            "Верхний пояс",
            "Основные стойки",
            "Промежуточные стойки",
            "Опорные раскосы",
            "Промежуточные раскосы"
        ]

        stress_types = ["Сжатие", "Растяжение"]

        df_final.insert(0, "اسم العنصر", element_names[0])  # يمكنك التعديل هنا لاحقًا
        df_final.insert(1, "نوع الإجهاد", stress_types[0])

        col_num_3 = df_final.columns[3]

        def set_stress_type_based_on_col3(val):
            try:
                val = float(val)
                if val < 0:
                    return "Сжатие"
                else:
                    return "Растяжение"
            except:
                return "Сжатие"

        df_final["نوع الإجهاد"] = df_final[col_num_3].apply(set_stress_type_based_on_col3)

        number_col = df_final.columns[3]
        text_col = df_final.columns[2]

        grouped_texts = df_final.groupby(number_col)[text_col] \
            .apply(lambda x: ' - '.join(map(str, x.unique()))) \
            .reset_index()

        df_rest = df_final.drop(columns=[text_col]).drop_duplicates(subset=[number_col])
        df_merged = pd.merge(grouped_texts, df_rest, on=number_col, how='left')

        cols_order = ['اسم العنصر', 'نوع الإجهاد', text_col] + [col for col in df_merged.columns if col not in ['اسم العنصر', 'نوع الإجهاد', text_col]]
        df_merged = df_merged[cols_order]

        if len(df_merged.columns) >= 7:
            cols_to_drop = df_merged.columns[4:7]
            df_merged = df_merged.drop(columns=cols_to_drop)

        df_merged["Геометрическая длина l, СМ"] = 0.0
        df_merged["Расчетные длины в плоскости lx,ef, СМ"] = 0.0
        df_merged["из плоскости ly,ef, СМ"] = 0.0
        df_merged["Ry"] = 350
        df_merged["γc"] = 1.0
        df_merged["λ"] = ""
        df_merged["Е"] = 2.06e5
        df_merged["𝜑"] = ""
        df_merged["λ̅"] = ""

        st.markdown("### ✏️ الجدول قابل للتعديل:")

        gb = GridOptionsBuilder.from_dataframe(df_merged)

        gb.configure_column(
            "اسم العنصر",
            editable=True,
            cellEditor='agSelectCellEditor',
            cellEditorParams={'values': element_names}
        )
        gb.configure_column(
            "نوع الإجهاد",
            editable=True,
            cellEditor='agSelectCellEditor',
            cellEditorParams={'values': stress_types}
        )

        editable_columns = ["Геометрическая длина l, СМ", "Расчетные длины в плоскости lx,ef, СМ",
                            "из плоскости ly,ef, СМ", "Ry", "γc", "λ", "Е", "𝜑", "λ̅"]

        for col in editable_columns:
            gb.configure_column(col, editable=True)

        gb.configure_default_column(editable=True)

        grid_options = gb.build()

        grid_response = AgGrid(
            df_merged,
            gridOptions=grid_options,
            data_return_mode=DataReturnMode.FILTERED_AND_SORTED,
            update_mode=GridUpdateMode.MODEL_CHANGED,
            fit_columns_on_grid_load=True,
            enable_enterprise_modules=False,
            height=450,
            reload_data=True
        )

        df_edited = grid_response['data']
        

        def update_lambda(row):
            if row["نوع الإجهاد"] == "Растяжение":
                return "-"
            elif row["نوع الإجهاد"] == "Сжатие":
                if str(row["λ"]).strip() in ["", "-", "nan", "None"]:
                    return 80
                else:
                    return row["λ"]
            return row["λ"]

        df_edited["λ"] = df_edited.apply(update_lambda, axis=1)

        def compute_lambda_bar(row):
            if row["نوع الإجهاد"] == "Сжатие":
                try:
                    λ = float(row["λ"])
                    Ry = float(row["Ry"])
                    E = float(row["Е"])
                    result = λ * np.sqrt(Ry / E)
                    return round(result, 3)
                except:
                    return "-"
            else:
                return "-"

        df_edited["λ̅"] = df_edited.apply(compute_lambda_bar, axis=1)
        

        df_edited["𝜑"] = df_edited.apply(calculate_phi, axis=1)

        df_edited["A_тр"] = df_edited.apply(calculate_A_tr, axis=1)

        def calc_new_column(val):
            try:
                val_clean = str(val).replace('.', '').replace(',', '.')
                num = float(val_clean)
                return round(num / 2, 3)
            except:
                return "-"

        if "A_тр" in df_edited.columns:
            df_edited["A_тр(1-уголка)"] = df_edited["A_тр"].apply(calc_new_column)
        else:
            st.warning("⚠️ العمود 'A_тр' غير موجود، لم يتم إضافة العمود 'A_тр(1-уголка)'.")

        n_col_name = df_edited.columns[3]
        df_edited["толщина фасонка"] = df_edited.apply(lambda row: calculate_thickness(row, n_col_name), axis=1)

        # إضافة عمود Сечения بعد толщинa фасонка
        insert_after_col = "толщина фасонка"
        pos = df_edited.columns.get_loc(insert_after_col)
        df_edited.insert(pos + 1, "Сечения", "")  # عمود جديد فارغ
        df_edited.insert(pos + 2, "A,см2", "")  # عمود جديد فارغ للمستخدم
        df_edited.insert(pos + 3, "ix", "")  # عمود جديد فارغ للمستخدم
        df_edited.insert(pos + 4, "iy", "-")  # عمود جديد فارغ للمستخدم
        df_edited.insert(pos + 5, "λx", "")  # عمود جديد فارغ للمستخدم
        df_edited.insert(pos + 6, "λy", "-")  # عمود جديد فارغ للمستخدم
        df_edited.insert(pos + 7, "λmax", "-")  # عمود جديد فارغ للمستخدم
        df_edited.insert(pos + 8, "λ ̅max", "-")  # عمود جديد فارغ للمستخدم
        df_edited.insert(pos + 9, "𝜑е", "-")  # عمود جديد فارغ للمستخدم
        df_edited.insert(pos + 10, "α", "-")  # عمود جديد فارغ للمستخدم
        df_edited.insert(pos + 11, "Проверка ?", "-")  # عمود جديد فارغ للمستخدم
        df_edited.insert(pos + 12, "λu", "-")  # عمود جديد فارغ للمستخدم
        df_edited.insert(pos + 13, "Проверка гибкость", "-")  # عمود جديد فارغ للمستخدم
        


        st.markdown("### 📋 جدول مع عمود 'Сечения' للاختيار:")
        

        section_types = [
        "50x50x3", "50x50x3.5", "50x50x4", "50x50x4,5", "50x50x5", "50x50x5,5", "50x50x6",
        "60x60x3", "60x60x3,5", "60x60x4", "60x60x4,5", "60x60x5", "60x60x5,5", "60x60x6",
        "70x70x4", "70x70x4,5", "70x70x5", "70x70x5,5", "70x70x6", "70x70x6,5", "70x70x7",
        "80x80x4", "80x80x4,5", "80x80x5", "80x80x5,5", "80x80x6", "80x80x6,5", "80x80x7",
        "80x80x7,5", "80x80x8", "90x90x4", "90x90x4,5", "90x90x5", "90x90x5,5", "90x90x6",
        "90x90x6,5", "90x90x7", "90x90x7,5", "90x90x8", "100x100x3", "100x100x4,5", "100x100x5",
        "100x100x5,5", "100x100x6", "100x100x6,5", "100x100x7", "100x100x7,5", "100x100x8",
        "120x120x4", "120x120x4,5", "120x120x5", "120x120x5,5", "120x120x6", "120x120x6,5",
        "120x120x7", "120x120x7,5", "120x120x8", "140x140x5", "140x140x5,5", "140x140x6",
        "140x140x6,5", "140x140x7", "140x140x7,5", "140x140x8", "150x150x5", "150x150x5,5",
        "150x150x6", "150x150x6,5", "150x150x7", "150x150x7,5", "150x150x8", "160x160x5",
        "160x160x5,5", "160x160x6", "160x160x6,6", "160x160x7", "160x160x7,5", "160x160x8",
        "180x180x5", "180x180x5,5", "180x180x6", "180x180x6,5", "180x180x7", "180x180x7,5",
        "180x180x8", "180x180x8,5", "180x180x9", "180x180x9,5", "180x180x10", "200x200x6",
        "200x200x6,5", "200x200x7", "200x200x7,5", "200x200x8", "200x200x8,5", "200x200x9",
        "200x200x9,5", "200x200x10", "200x200x10,5", "200x200x11", "200x200x11,5", "200x200x12",
        "250x250x6", "250x250x6,5", "250x250x7", "250x250x7,5", "250x250x8", "250x250x8,5",
        "250x250x9", "250x250x9,5", "250x250x10", "250x250x10,5", "250x250x11", "250x250x11,5",
        "250x250x12", "300x300x6", "300x300x6,5", "300x300x7", "300x300x7,5", "300x300x8",
        "300x300x8,5", "300x300x9", "300x300x9,5", "300x300x10", "300x300x10,5", "300x300x11",
        "300x300x11,5", "300x300x12", "300x300x12,5", "300x300x13", "300x300x13,5", "300x300x14",
        "300x300x14,5", "300x300x15", "300x300x15,5", "300x300x16", "300x300x16,5", "300x300x17",
        "300x300x17,5", "300x300x18", "300x300x18,5", "300x300x19", "300x300x20", "300x300x21",
        "300x300x22", "350x350x6", "350x350x6,5", "350x350x7", "350x350x7,5", "350x350x8",
        "350x350x8,5", "350x350x9", "350x350x9,5", "350x350x10", "350x350x10,5", "350x350x11",
        "350x350x11,5", "350x350x12", "350x350x12,5", "350x350x13", "350x350x13,5", "350x350x14,5",
        "350x350x15", "350x350x15,5", "350x350x16", "350x350x16,5", "350x350x17", "350x350x17,5",
        "350x350x18", "350x350x18,5", "350x350x19", "350x350x20", "350x350x21", "350x350x22",
        "400x400x7", "400x400x7,5", "400x400x8", "400x400x8,5", "400x400x9", "400x400x9,5",
        "400x400x10", "400x400x10,5", "400x400x11", "400x400x11,5", "400x400x12", "400x400x12,5",
        "400x400x13", "400x400x13,5", "400x400x14", "400x400x14,5", "400x400x15", "400x400x15,5",
        "400x400x16", "400x400x16,5", "400x400x17", "400x400x17,5", "400x400x18", "400x400x18,5",
        "400x400x19", "400x400x20", "400x400x21", "400x400x22", "450x450x7", "450x450x7,5",
        "450x450x8", "450x450x8,5", "450x450x9", "450x450x9,5", "450x450x10", "450x450x10,5",
        "450x450x11", "450x450x11,5", "450x450x12", "450x450x12,5", "450x450x13", "450x450x13,5",
        "450x450x14", "450x450x14,5", "450x450x15", "450x450x15,5", "450x450x16", "450x450x16,5",
        "450x450x17", "450x450x17,5", "450x450x18", "450x450x18,5", "450x450x19", "450x450x20",
        "450x450x21", "450x450x22", "500x500x8", "500x500x8,5", "500x500x9", "500x500x9,5",
        "500x500x10", "500x500x10,5", "500x500x11", "500x500x11,5", "500x500x12", "500x500x12,5",
        "500x500x13", "500x500x13,5", "500x500x14", "500x500x14,5", "500x500x15", "500x500x15,5",
        "500x500x16", "500x500x16,5", "500x500x17", "500x500x17,5", "500x500x18", "500x500x18,5",
        "500x500x19", "500x500x20", "500x500x21", "500x500x22"
]

   



        gb2 = GridOptionsBuilder.from_dataframe(df_edited)
        gb2.configure_column(
            "Сечения",
            editable=True,
            cellEditor='agSelectCellEditor',
            cellEditorParams={'values': section_types}
        )
       
        
        gb2.configure_column("A,см2", editable=True)
        gb2.configure_column("ix", editable=True)
        gb2.configure_column("iy", editable=True)
        gb2.configure_column("λx", editable=True)
        gb2.configure_column("λy", editable=True)
        gb2.configure_column("λmax", editable=True)
        gb2.configure_column("λ ̅max", editable=True)
        gb2.configure_column("𝜑е", editable=True)
        gb2.configure_column("α", editable=True)
        gb2.configure_column("Проверка ?", editable=True)
        gb2.configure_column("λu", editable=True)
        gb2.configure_column("Проверка гибкость", editable=True)


        grid_options2 = gb2.build()

        grid_response2 = AgGrid(
            df_edited,
            gridOptions=grid_options2,
            data_return_mode=DataReturnMode.FILTERED_AND_SORTED,
            update_mode=GridUpdateMode.MODEL_CHANGED,
            fit_columns_on_grid_load=True,
            enable_enterprise_modules=False,
            height=450,
            reload_data=True
        )
        

        df_final_result = grid_response2['data']
        

        # st.markdown("### ✅ النتيجة النهائية:")
        # st.dataframe(df_final_result)

    except Exception as e:
        st.error(f"❌ حدث خطأ أثناء معالجة الملف: {e}")
else:
    st.info("📌 يرجى رفع ملف Excel من الشريط الجانبي")


section_data2 = {
    "50x50x3":    {"A": 5.41,   "ix": 1.9,   "iy": 1.9},
    "50x50x3.5":  {"A": 6.19,   "ix": 1.87,  "iy": 1.87},
    "50x50x4":    {"A": 6.95,   "ix": 1.85,  "iy": 1.85},
    "50x50x4.5":  {"A": 7.67,   "ix": 1.82,  "iy": 1.82},
    "50x50x5":    {"A": 8.36,   "ix": 1.8,   "iy": 1.8},
    "50x50x5.5":  {"A": 9.01,   "ix": 1.77,  "iy": 1.77},
    "50x50x6":    {"A": 9.63,   "ix": 1.75,  "iy": 1.75},
    "60x60x3":    {"A": 6.61,   "ix": 2.31,  "iy": 2.31},
    "60x60x3.5":  {"A": 7.59,   "ix": 2.28,  "iy": 2.28},
    "60x60x4":    {"A": 8.55,   "ix": 2.26,  "iy": 2.26},
    "60x60x4.5":  {"A": 9.47,   "ix": 2.23,  "iy": 2.23},
    "60x60x5":    {"A": 10.36,  "ix": 2.21,  "iy": 2.21},
    "60x60x5.5":  {"A": 11.21,  "ix": 2.18,  "iy": 2.18},
    "60x60x6":    {"A": 12.03,  "ix": 2.16,  "iy": 2.16},
    "70x70x4":    {"A": 10.15,  "ix": 2.66,  "iy": 2.66},
    "70x70x4.5":  {"A": 11.27,  "ix": 2.64,  "iy": 2.64},
    "70x70x5":    {"A": 12.36,  "ix": 2.62,  "iy": 2.62},
    "70x70x5.5":  {"A": 13.41,  "ix": 2.59,  "iy": 2.59},
    "70x70x6":    {"A": 14.43,  "ix": 2.57,  "iy": 2.57},
    "70x70x6.5":  {"A": 15.06,  "ix": 2.51,  "iy": 2.51},
    "70x70x7":    {"A": 15.96,  "ix": 2.48,  "iy": 2.48},
    "80x80x4":    {"A": 11.75,  "ix": 3.07,  "iy": 3.07},
    "80x80x4.5":  {"A": 13.07,  "ix": 3.05,  "iy": 3.05},
    "80x80x5":    {"A": 14.36,  "ix": 3.02,  "iy": 3.02},
    "80x80x5.5":  {"A": 15.61,  "ix": 3,     "iy": 3},
    "80x80x6":    {"A": 16.83,  "ix": 2.97,  "iy": 2.97},
    "80x80x6.5":  {"A": 17.66,  "ix": 2.92,  "iy": 2.92},
    "80x80x7":    {"A": 18.76,  "ix": 2.9,   "iy": 2.9},
    "80x80x7.5":  {"A": 19.82,  "ix": 2.87,  "iy": 2.87},
    "80x80x8":    {"A": 20.84,  "ix": 2.84,  "iy": 2.84},
    "90x90x4":    {"A": 13.35,  "ix": 3.48,  "iy": 3.48},
    "90x90x4.5":  {"A": 14.76,  "ix": 3.45,  "iy": 3.45},
    "90x90x5":    {"A": 16.12,  "ix": 3.42,  "iy": 3.42},
    "90x90x5.5":  {"A": 17.45,  "ix": 3.39,  "iy": 3.39},
    "90x90x6":    {"A": 18.74,  "ix": 3.36,  "iy": 3.36},
    "90x90x6.5":  {"A": 19.97,  "ix": 3.33,  "iy": 3.33},
    "90x90x7":    {"A": 21.17,  "ix": 3.3,   "iy": 3.3},
    "90x90x7.5":  {"A": 22.32,  "ix": 3.27,  "iy": 3.27},
    "90x90x8":    {"A": 23.43,  "ix": 3.24,  "iy": 3.24},
    "100x100x4":  {"A": 14.9,   "ix": 3.91,  "iy": 3.91},
    "100x100x4.5":{"A": 16.43,  "ix": 3.88,  "iy": 3.88},
    "100x100x5":  {"A": 17.91,  "ix": 3.85,  "iy": 3.85},
    "100x100x5.5":{"A": 19.35,  "ix": 3.82,  "iy": 3.82},
    "100x100x6":  {"A": 20.74,  "ix": 3.79,  "iy": 3.79},
    "100x100x6.5":{"A": 22.09,  "ix": 3.76,  "iy": 3.76},
    "100x100x7":  {"A": 23.4,   "ix": 3.73,  "iy": 3.73},
    "100x100x7.5":{"A": 24.66,  "ix": 3.7,   "iy": 3.7},
    "100x100x8":  {"A": 25.88,  "ix": 3.67,  "iy": 3.67},
}


# selected_section = st.selectbox("اختر مقطع:", section_data1.keys())

from st_aggrid.shared import GridUpdateMode, DataReturnMode

# بعد عرض الجدول AgGrid واستقبال البيانات المعدلة:

grid_response = AgGrid(
    df_edited,
    gridOptions=grid_options,
    data_return_mode=DataReturnMode.FILTERED_AND_SORTED,
    update_mode=GridUpdateMode.MODEL_CHANGED,
    fit_columns_on_grid_load=True,
    enable_enterprise_modules=False,
    height=450,
    reload_data=True
)

df_updated = pd.DataFrame(grid_response['data'])

# تحقق من تغييرات "Сечения" وحدث الأعمدة الأخرى:

def update_related_columns(df):
    for idx, row in df.iterrows():
        section = row["Сечения"]
        if section in section_data2:
            df.at[idx, "A,см2"] = section_data2[section]["A"]
            df.at[idx, "ix"] = section_data2[section]["ix"]
            df.at[idx, "iy"] = section_data2[section]["iy"]
            # اضف باقي الأعمدة اذا موجودة
    return df

df_final = update_related_columns(df_updated)

# اعرض الجدول النهائي
st.dataframe(df_final)

    # دالة لتحديث أعمدة A,см2 و ТФ حسب المقطع المختار في "Сечения"
def update_section_data(row):
    section = row.get("Сечения", "")
    if section in section_data2:
        row["A,см2"] = section_data2[section]["A"]
        row["ix"] = section_data2[section]["ix"]
        # يمكن تحديث كل عمود ТФ حسب سمك фасонка
        thickness = row.get("толщина фасонка", None)
        if thickness == 8:
            row["iy"] = section_data2[section]["iу"]
    #     elif thickness == 10:
    #         row["ТФ=10"] = section_data1[section]["iу_10"]
    #     elif thickness == 12:
    #         row["ТФ=12"] = section_data1[section]["iу_12"]
    #     elif thickness == 14:
    #         row["ТФ=14"] = section_data1[section]["iу_14"]
    #     else:
    #         # لو سمك غير معروف نصفر الأعمدة أو نتركها فارغة
    #         row["ТФ=8"] = "-"
    #         row["ТФ=10"] = "-"
    #         row["ТФ=12"] = "-"
    #         row["ТФ=14"] = "-"
    # else:
        # لو المقطع غير موجود نصفر القيم
        row["A,см2"] = ""
        row["iy"] = "-"
    return row

st.markdown("### ✅ النتيجة النهائية بعد تحديث بيانات المقاطع:")
st.dataframe(df_final_result)
# # # عرض النتيجة (لو تستخدم Streamlit)
# # import streamlit as st
# # st.markdown("### ✅ النتيجة النهائية بعد تحديث بيانات المقاطع:")
# # st.dataframe(df_with_numbers.style.apply(highlight_number_row, axis=1))

# st.markdown("### ✅ النتيجة النهائية بعد تحديث بيانات المقاطع:")
# st.dataframe(
#     df_with_numbers.style
#     .apply(highlight_number_row, axis=1)
#     .format(precision=3)
# )
        # يمكن تحديث كل عمود ТФ حسب سمك фасонка
    #     thickness = row.get("толщина фасонка", None)
    #     if thickness == 8:
    #         row["ТФ=8"] = section_data1[section]["iу_8"]
    #     elif thickness == 10:
    #         row["ТФ=10"] = section_data1[section]["iу_10"]
    #     elif thickness == 12:
    #         row["ТФ=12"] = section_data1[section]["iу_12"]
    #     elif thickness == 14:
    #         row["ТФ=14"] = section_data1[section]["iу_14"]
    #     else:
    #         # لو سمك غير معروف نصفر الأعمدة أو نتركها فارغة
    #         row["ТФ=8"] = "-"
    #         row["ТФ=10"] = "-"
    #         row["ТФ=12"] = "-"
    #         row["ТФ=14"] = "-"
    # else:
        # لو المقطع غير موجود نصفر القيم
    #     row["A,см2"] = ""
    #     row["ТФ=8"] = "-"
    #     row["ТФ=10"] = "-"
    #     row["ТФ=12"] = "-"
    #     row["ТФ=14"] = "-"
    # return row


# _________________________________________________________________________________________________________________
# _________________________________________________________________________________________________________________
# _________________________________________________________________________________________________________________
# _________________________________________________________________________________________________________________

# # بيانات الانتربوليشن
# lambda_bar_list = [0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.4, 2.6, 2.8, 3.0,
#                    3.2, 3.4, 3.6, 3.8, 4.0, 4.2, 4.4, 4.6, 4.8, 5.0, 5.2, 5.4, 5.6, 5.8,
#                    6.0, 6.2, 6.4, 6.6, 6.8, 7.0, 7.2, 7.4, 7.6, 7.8, 8.0, 8.5, 9.0, 9.5, 10.0]

# phi_list = [984, 956, 929, 901, 872, 842, 811, 778, 744, 709, 672, 635, 598, 562,
#             527, 493, 460, 430, 402, 375, 351, 329, 308, 289, 271, 255, 241, 226,
#             211, 198, 186, 174, 164, 155, 147, 139, 132, 125, 119, 105, 94, 84, 76]

# # --- استبدل df_final_result ببياناتك الحقيقية ---

# # دالة التحديث (لو عندك دالة update_section_data عرفها، أو احذف السطر ده)
# df_final_result = df_final_result.apply(update_section_data, axis=1)

# # تحويل الأعمدة الرقمية
# col6  = pd.to_numeric(df_final_result.iloc[:, 5], errors='coerce')
# col7  = pd.to_numeric(df_final_result.iloc[:, 6], errors='coerce')
# col8  = pd.to_numeric(df_final_result.iloc[:, 7], errors='coerce')
# col9  = pd.to_numeric(df_final_result.iloc[:, 8], errors='coerce')
# col11 = pd.to_numeric(df_final_result.iloc[:, 10], errors='coerce')
# col18 = pd.to_numeric(df_final_result.iloc[:, 17], errors='coerce')
# col19 = pd.to_numeric(df_final_result.iloc[:, 18], errors='coerce')
# col20 = pd.to_numeric(df_final_result.iloc[:, 19], errors='coerce')
# col21 = pd.to_numeric(df_final_result.iloc[:, 20], errors='coerce')
# col22 = pd.to_numeric(df_final_result.iloc[:, 21], errors='coerce')
# col23 = pd.to_numeric(df_final_result.iloc[:, 22], errors='coerce')
# col4  = pd.to_numeric(df_final_result.iloc[:, 3], errors='coerce')

# # العمود 24 = العمود 6 ÷ العمود 19
# df_final_result.iloc[:, 23] = (col6 / col19.replace(0, pd.NA)).round(3)

# # حساب العمود 25 بطريقة ذكية
# def smart_division(row):
#     for col in [col20, col21, col22, col23]:
#         val = col[row.name]
#         if pd.notna(val) and val != 0:
#             return round(col7[row.name] / val, 3)
#     return pd.NA

# df_final_result.iloc[:, 24] = df_final_result.apply(smart_division, axis=1)

# # العمود 26 = Max(24, 25)
# def max_col_24_25(row):
#     val1 = row.iloc[23]
#     val2 = row.iloc[24]
#     if pd.notna(val1) and pd.notna(val2):
#         return round(max(val1, val2), 3)
#     elif pd.notna(val1):
#         return round(val1, 3)
#     elif pd.notna(val2):
#         return round(val2, 3)
#     else:
#         return pd.NA

# df_final_result.iloc[:, 25] = df_final_result.apply(max_col_24_25, axis=1)

# # العمود 27 = حسب نوع القوة
# def compute_col27(row):
#     col2 = str(row.iloc[1])
#     val26 = row.iloc[25]
#     col8_val = row.iloc[7]
#     col11_val = row.iloc[10]
#     val24 = row.iloc[23]
#     val25 = row.iloc[24]

#     try:
#         if col2 == "Сжатие":
#             if pd.notna(val26) and pd.notna(col8_val) and pd.notna(col11_val) and col11_val != 0:
#                 return round(val26 * np.sqrt(col8_val / col11_val), 3)
#         elif col2 == "Растяжение":
#             if pd.notna(val24) and pd.notna(val25):
#                 return round(max(val24, val25), 3)
#             elif pd.notna(val24):
#                 return round(val24, 3)
#             elif pd.notna(val25):
#                 return round(val25, 3)
#     except:
#         return pd.NA

#     return pd.NA

# df_final_result.iloc[:, 26] = df_final_result.apply(compute_col27, axis=1)

# # العمود 28: حساب 𝜑 باستخدام الانتربوليشن
# def interpolate_phi(row):
#     col2_val = str(row.iloc[1])
#     if col2_val == "Сжатие":
#         x = row.iloc[26]
#         if pd.isna(x):
#             return pd.NA
#         if x <= lambda_bar_list[0]:
#             val = phi_list[0]
#         elif x >= lambda_bar_list[-1]:
#             val = phi_list[-1]
#         else:
#             val = np.interp(x, lambda_bar_list, phi_list)
#         return round(val / 1000, 4)
#     elif col2_val == "Растяжение":
#         return "-"
#     else:
#         return pd.NA

# df_final_result.iloc[:, 27] = df_final_result.apply(interpolate_phi, axis=1)

# # العمود 29: الحساب النهائي مع تحويل العمود 4 لموجب
# def compute_col29(row):
#     col2 = str(row.iloc[1])            # العمود 2
#     col4_val = abs(row.iloc[3])        # العمود 4 (نأخذ القيمة المطلقة)
#     col8_val = row.iloc[7]             # العمود 8
#     col9_val = row.iloc[8]             # العمود 9
#     col18_val = row.iloc[17]           # العمود 18
#     col28_val = row.iloc[27]           # العمود 28 (𝜑)

#     try:
#         if pd.notna(col4_val) and pd.notna(col8_val) and pd.notna(col9_val) and pd.notna(col18_val) and col18_val != 0:
#             if col2 == "Сжатие" and pd.notna(col28_val) and col28_val != 0:
#                 denominator = col18_val * 2 * ((col8_val / 10) * col9_val * col28_val)
#                 if denominator != 0:
#                     return round(col4_val / denominator, 4)
#             elif col2 == "Растяжение":
#                 denominator = col18_val * 2 * ((col8_val / 10) * col9_val)
#                 if denominator != 0:
#                     return round(col4_val / denominator, 4)
#     except:
#         return pd.NA

#     return pd.NA

# df_final_result.iloc[:, 28] = df_final_result.apply(compute_col29, axis=1)

# # العمود 30: علامة فحص بناءً على العمود 29
# def check_col29_status(row):
#     val29 = row.iloc[28]
#     if pd.notna(val29):
#         return "✅" if val29 < 1 else "❌"
#     return pd.NA

# df_final_result.iloc[:, 29] = df_final_result.apply(check_col29_status, axis=1)

# # العمود 31: حساب جديد بناءً على العمود 2 و 29
# def compute_col31(row):
#     col2 = str(row.iloc[1]).strip()
#     val29 = row.iloc[28]  # قيمة العمود 29

#     if pd.isna(val29):
#         return pd.NA

#     if col2 == "Сжатие":
#         result = 180 - 60 * val29
#         return round(result, 3)
#     elif col2 == "Растяжение":
#         return 400
#     else:
#         return pd.NA

# df_final_result.iloc[:, 30] = df_final_result.apply(compute_col31, axis=1)

# # العمود 32: التحقق من القيم حسب نوع القوة
# def compute_col32(row):
#     col2 = str(row.iloc[1]).strip()     # العمود 2
#     val26 = row.iloc[25]                # العمود 26
#     val31 = row.iloc[30]                # العمود 31

#     if col2 == "Сжатие":
#         if pd.notna(val26) and pd.notna(val31):
#             return "✅" if val31 > val26 else "❌"
#     elif col2 == "Растяжение":
#         if pd.notna(val26):
#             return "✅" if val26 < 400 else "❌"
#     return pd.NA

# df_final_result.iloc[:, 31] = df_final_result.apply(compute_col32, axis=1)




# # إضافة صف أرقام الأعمدة في أول الجدول
# number_row = [str(i + 1) for i in range(len(df_final_result.columns))]
# df_with_numbers = pd.concat(
#     [pd.DataFrame([number_row], columns=df_final_result.columns), df_final_result],
#     ignore_index=True
# )


# # تلوين الصف الأول
# def highlight_number_row(row):
#     return ['background-color: lightgray; font-weight: bold;' if row.name == 0 else '' for _ in row]

# # # عرض النتيجة (لو تستخدم Streamlit)
# # import streamlit as st
# # st.markdown("### ✅ النتيجة النهائية بعد تحديث بيانات المقاطع:")
# # st.dataframe(df_with_numbers.style.apply(highlight_number_row, axis=1))

# st.markdown("### ✅ النتيجة النهائية بعد تحديث بيانات المقاطع:")
# st.dataframe(
#     df_with_numbers.style
#     .apply(highlight_number_row, axis=1)
#     .format(precision=3)
# )



# # _________________________________________________________________________________________________________________
# # _________________________________________________________________________________________________________________
# # _________________________________________________________________________________________________________________
# # _________________________________________________________________________________________________________________

# # --- جدول الرموز والوصف ---
# data = {
#     "Обозначение": ["Ry", "E", "l", "lx,ef", "ly,ef", "γc", "𝜑"],
#     "Описание": [
#         "расчетное сопротивление стали растяжению, сжатию, изгибу по пределу текучести",
#         "модуль упругости материала",
#         "геометрическая длина элемента (расстояние от узла до узла);",
#         "расчетная длина элемента фермы в плоскости фермы;",
#         "расчетная длина элемента фермы из плоскости фермы",
#         "коэффициент условий работы",
#         "коэффициент устойчивости при центральном сжатии",
#     ]
# }
# df_symbols = pd.DataFrame(data)

# # --- قائمة الأعمدة للاختيار ---
# all_columns = df_with_numbers.columns.tolist()

# # --- حفظ الجداول في حالة الجلسة ---
# if "table_count" not in st.session_state:
#     st.session_state.table_count = 1

# if "saved_tables" not in st.session_state:
#     st.session_state.saved_tables = []

# # --- لكل جدول، نعرض اختيار أعمدة وزر ---
# for i in range(st.session_state.table_count):
#     with st.expander(f"🧩 اختر الأعمدة التي تريد عرضها في جدول رقم {i+1}"):
#         selected_columns = st.multiselect(
#             f"📋 الأعمدة لجدول رقم {i+1}",
#             options=all_columns,
#             key=f"columns_select_{i}"
#         )

#         if st.button(f"➕ إنشاء جدول رقم {i+1}", key=f"create_btn_{i}"):
#             if selected_columns:
#                 st.session_state.saved_tables.append(selected_columns.copy())
#                 st.success(f"✅ تم إنشاء جدول رقم {len(st.session_state.saved_tables)} بنجاح.")
#             else:
#                 st.warning("⚠️ يرجى اختيار عمود واحد على الأقل قبل إنشاء الجدول.")

# # --- زر إضافة جدول جديد ---
# if st.button("➕ إضافة جدول جديد"):
#     st.session_state.table_count += 1

# # --- عرض كل الجداول التي تم إنشاؤها ---
# if st.session_state.saved_tables:
#     st.markdown("### 📑 الجداول المُنشأة:")
#     for idx, cols in enumerate(st.session_state.saved_tables):
#         st.markdown(f"#### 📋 جدول رقم {idx+1} (الأعمدة: {', '.join(cols)})")
#         st.dataframe(
#             df_with_numbers[cols].style
#             .apply(highlight_number_row, axis=1)
#             .format(precision=3)
#         )

# # --- عرض جدول الرموز والوصف ---
# st.markdown("### 📘 Обозначения и описания:")
# st.table(df_symbols)

# # --- تجهيز الجداول للتحميل ---
# tables_dict = {}

# # نضيف الجداول المختارة
# for i, cols in enumerate(st.session_state.saved_tables):
#     tables_dict[f"جدول رقم {i+1}"] = df_with_numbers[cols]

# # نضيف جدول الرموز والوصف
# tables_dict["جدول الرموز والوصف"] = df_symbols

# # --- اختيار الجداول للتحميل ---
# table_options = list(tables_dict.keys())
# selected_to_download = st.multiselect("اختر الجداول التي تريد تحميلها:", options=table_options)

# if st.button("⬇️ تحميل الجداول المختارة كملف Excel"):
#     if selected_to_download:
#         output = io.BytesIO()
#         with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
#             for table_name in selected_to_download:
#                 df_to_save = tables_dict[table_name]
#                 sheet_name = table_name.replace(" ", "_")[:31]
#                 df_to_save.to_excel(writer, sheet_name=sheet_name, index=False)

#                 worksheet = writer.sheets[sheet_name]
#                 for i, col in enumerate(df_to_save.columns):
#                     max_len = max(
#                         df_to_save[col].astype(str).map(len).max(),
#                         len(str(col))
#                     )
#                     worksheet.set_column(i, i, max_len + 2)

#         output.seek(0)

#         st.download_button(
#             label="⬇️ اضغط هنا لتحميل ملف Excel",
#             data=output,
#             file_name="filtered_tables.xlsx",
#             mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
#         )
#     else:
#         st.warning("⚠️ يرجى اختيار جدول واحد على الأقل للتحميل.")


# # _________________________________________________________________________________________________________________
# # _________________________________________________________________________________________________________________
# # _________________________________________________________________________________________________________________
# # _________________________________________________________________________________________________________________
