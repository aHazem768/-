import streamlit as st
import pandas as pd
import numpy as np
from st_aggrid import AgGrid, GridOptionsBuilder

# عنوان التطبيق
st.title("📐 Расчёт фермы из нескольких элементов")
st.sidebar.title("Меню")

# تفعيل الحساب من القائمة الجانبية
show_truss_calc = st.sidebar.checkbox("Расчёт фермы из нескольких элементов")

# ----------------------------------------
# بيانات الجداول الخاصة بأنواع البروفيليات (مصغرة 𝜑 على 1000)
# Уголки
lambda_bar_list_ugolki = [0.4, 0.6, 0.8, 1.0, ... , 10.0]  # اختصرت للقطة
phi_list_ugolki = [984, 956, 929, 901, ..., 76]

# Гнутосварные замкнутые
lambda_bar_list_gnut = [0.4, 0.6, 0.8, 1.0, ..., 10.0]
phi_list_gnut = [1000, 994, 981, 968, ..., 76]

# Двутавры
lambda_bar_list_dvutavry = [0.4, 0.6, 0.8, 1.0, ..., 10.0]
phi_list_dvutavry = [1000, 986, 967, 948, ..., 76]

# ----------------------------------------
# دالة interpolate_phi تحسب قيمة 𝜑 باستخدام interpolation من القائمة المناسبة حسب نوع البروفيلي
def interpolate_phi(lambda_bar_value, profile_type):
    if lambda_bar_value == "" or lambda_bar_value is None:
        return ""
    try:
        if profile_type == "Гнутосварные замкнутые":
            raw_phi = float(np.interp(lambda_bar_value, lambda_bar_list_gnut, phi_list_gnut))
        elif profile_type == "Уголки":
            raw_phi = float(np.interp(lambda_bar_value, lambda_bar_list_ugolki, phi_list_ugolki))
        elif profile_type == "Двутавры":
            raw_phi = float(np.interp(lambda_bar_value, lambda_bar_list_dvutavry, phi_list_dvutavry))
        else:
            return ""  # يمكن إضافة أنواع أخرى لاحقاً
        return raw_phi / 1000  # قسمة النتيجة على 1000 حسب المطلوب
    except Exception:
        return ""

# ----------------------------------------
# دالة حساب A_тр بناءً على بيانات الصف
def calc_A_tr(row):
    try:
        # جلب القيمة N من العمود الهدف والتأكد من وجودها
        N_raw = row.get(target_col, None)
        if N_raw is None or N_raw == '':
            print("N value missing or empty")
            return ""

        N = abs(float(N_raw))

        # جلب أو تعيين القيم الافتراضية
        gamma_c_raw = row.get("γc", None)
        gamma_c = float(gamma_c_raw) if gamma_c_raw not in [None, ''] else 1

        Ry_raw = row.get("Ry", None)
        Ry = float(Ry_raw) if Ry_raw not in [None, ''] else 350

        phi_raw = row.get("𝜑", None)
        phi = float(phi_raw) if phi_raw not in [None, ''] else 1

        working_mode = row.get("Работать на ?", "").strip()

        print(f"N={N}, gamma_c={gamma_c}, Ry={Ry}, phi={phi}, Работать на ?='{working_mode}'")

        # حسب وضع العمل حساب A_тр
        if working_mode == "Сжатие":
            if gamma_c > 0 and phi > 0 and Ry > 0:
                result = N / (gamma_c * phi * Ry / 10)
                print(f"Result for Сжатие: {result}")
                return result
            else:
                print("Invalid parameters for Сжатие")
                return ""
        elif working_mode == "Растяжение":
            if gamma_c > 0 and Ry > 0:
                result = N / (gamma_c * Ry / 10)
                print(f"Result for Растяжение: {result}")
                return result
            else:
                print("Invalid parameters for Растяжение")
                return ""
        else:
            print(f"Unknown Работать на ? value: '{working_mode}'")
            return ""
    except Exception as e:
        print(f"Exception in calc_A_tr: {e}")
        return ""

# ----------------------------------------
# الجزء الرئيسي الذي يتم تنفيذه إذا تم تفعيل الحساب
if show_truss_calc:
    uploaded_file = st.sidebar.file_uploader("Загрузить Excel файл", type=["xlsx"])

    if uploaded_file is not None:
        try:
            df_excel = pd.read_excel(uploaded_file)
            st.success("✅ Файл успешно загружен!")

            # تحديد الأعمدة المهمة: اسم العنصر + N (КН)
            cols_to_keep = [0, 6]
            cols_to_keep = [i for i in cols_to_keep if i < len(df_excel.columns)]

            # تصفية البيانات وتعبئة الفراغات
            df_filtered = df_excel.iloc[:, cols_to_keep].fillna(0)
            df_filtered.iloc[:, 1:] = df_filtered.iloc[:, 1:].apply(pd.to_numeric, errors='coerce').fillna(0)

            target_col = df_filtered.columns[1]

            # حساب القيمة المطلقة لـ N واختيار القيم الأكبر
            df_filtered["abs_val"] = df_filtered[target_col].abs()
            idx_max = df_filtered.groupby(df_filtered.columns[0])["abs_val"].idxmax()
            df_final = df_filtered.loc[idx_max].reset_index(drop=True).drop(columns=["abs_val"])

            # إضافة عمود نوع البروفيلي إن لم يكن موجود
            if "Тип профиля" not in df_final.columns:
                df_final["Тип профиля"] = ""

            # خيارات أسماء العناصر
            predmet_choices = [
                "Нижний пояс", "Верхний пояс", "Основные стойки",
                "Промежуточные стойки", "Опорные раскосы", "Промежуточные раскосы"
            ]

            # دالة لتحديد وضع العمل بناءً على إشارة N
            def calc_rabotat_na(n_value):
                return "Сжатие" if n_value < 0 else "Растяжение"

            df_final["Работать на ?"] = df_final[target_col].apply(calc_rabotat_na)

            # دالة لحساب λ حسب نوع العنصر ووضع العمل
            def calc_lambda(row):
                if row["Работать на ?"] == "Сжатие":
                    if row["Название предмета"] == "Опорные раскосы":
                        return 100
                    elif row["Название предмета"] in ["Промежуточные раскосы", "Основные стойки", "Промежуточные стойки"]:
                        return 120
                    else:
                        return 80
                else:  # Растяжение
                    return "-"

            # دالة لحساب λ̅ حسب λ و Ry و E
            def calc_lambda_bar(row):
                try:
                    lam = row.get("λ")
                    if isinstance(lam, str) and (lam.strip() == "-" or lam.strip() == ""):
                        return ""
                    lam = float(lam)
                    Ry = float(row.get("Ry", 350))
                    E = float(row.get("Е", 2.06e5))
                    return lam * np.sqrt(Ry / E)
                except Exception:
                    return ""

            # دالة تجهيز خيارات جدول AgGrid
            def get_grid_options(dataframe):
                gb = GridOptionsBuilder.from_dataframe(dataframe)
                gb.configure_default_column(editable=True)

                if "Тип профиля" in dataframe.columns:
                    gb.configure_column(
                        "Тип профиля",
                        cellEditor='agSelectCellEditor',
                        cellEditorParams={'values': ['Двутавры', 'Гнутосварные замкнутые', 'Уголки']}
                    )
                if "Работать на ?" in dataframe.columns:
                    gb.configure_column(
                        "Работать на ?",
                        cellEditor='agSelectCellEditor',
                        cellEditorParams={'values': ['Сжатие', 'Растяжение']}
                    )
                if "Название предмета" in dataframe.columns:
                    gb.configure_column(
                        "Название предмета",
                        cellEditor='agSelectCellEditor',
                        cellEditorParams={'values': predmet_choices}
                    )
                if "γc" in dataframe.columns:
                    gb.configure_column(
                        "γc",
                        cellEditor='agSelectCellEditor',
                        cellEditorParams={'values': ['1', '0.8']}
                    )
                # السماح بتحرير بعض الأعمدة
                for col in ["λ", "Ry", "Е"]:
                    if col in dataframe.columns:
                        gb.configure_column(col, editable=True)
                # جعل بعض الأعمدة غير قابلة للتحرير
                for col in ["λ̅", "𝜑"]:
                    if col in dataframe.columns:
                        gb.configure_column(col, editable=False)

                return gb.build()

            # عرض الجدول الرئيسي مع إمكانية التعديل
            grid_options_main = get_grid_options(df_final)
            grid_response = AgGrid(df_final, gridOptions=grid_options_main, editable=True)
            edited_df = pd.DataFrame(grid_response['data'])

            st.write("Таблица с выбранными типами профилей:")
            st.dataframe(edited_df)
            st.markdown("---")

            # إعداد الأعمدة الإضافية لكل نوع بروفيل
            extra_columns_dict = {
                "Двутавры": [
                    "Работать на ?", "Название предмета", "γc", "Ry", "Е", "λ",
                    "Геометрическая длина l, СМ", "Расчетные длины в плоскости lx,ef, СМ",
                    "из плоскости ly,ef, СМ", "λ̅", "𝜑", "A_тр",
                    "Сечения", "h", "b", "t", "s", "iz", "iy"
                ],
                "Гнутосварные замкнутые": [
                    "Работать на ?", "Название предмета", "γc", "Ry", "Е", "λ",
                    "Геометрическая длина l, СМ", "Расчетные длины в плоскости lx,ef, СМ",
                    "из плоскости ly,ef, СМ", "λ̅", "𝜑", "A_тр",
                    "Сечения", "h", "b", "t", "s", "iz", "iy"
                ],
                "Уголки": [
                    "Работать на ?", "Название предмета", "γc", "Ry", "Е", "λ",
                    "Геометрическая длина l, СМ", "Расчетные длины в плоскости lx,ef, СМ",
                    "из плоскости ly,ef, СМ", "λ̅", "𝜑", "A_тр",
                    "Сечения", "h", "b", "t", "s", "iz", "iy"
                ]
            }

            # تقسيم الإطارات حسب نوع البروفيل
            df_ugolki = edited_df[edited_df["Тип профиля"] == "Уголки"].copy()
            df_gnut = edited_df[edited_df["Тип профиля"] == "Гнутосварные замкнутые"].copy()
            df_dvutavry = edited_df[edited_df["Тип профиля"] == "Двутавры"].copy()

            # تهيئة الأعمدة الإضافية إذا لم تكن موجودة
            def init_extra_cols(df, cols):
                for col in cols:
                    if col not in df.columns:
                        df[col] = ""

            init_extra_cols(df_ugolki, extra_columns_dict["Уголки"])
            init_extra_cols(df_gnut, extra_columns_dict["Гнутосварные замкнутые"])
            init_extra_cols(df_dvutavry, extra_columns_dict["Двутавры"])

            # حساب λ بناءً على الحالة
            for df_part in [df_ugolki, df_gnut, df_dvutavry]:
                df_part["λ"] = df_part.apply(calc_lambda, axis=1)

            # حساب λ̅
            for df_part in [df_ugolki, df_gnut, df_dvutavry]:
                df_part["λ̅"] = df_part.apply(calc_lambda_bar, axis=1)

            # حساب 𝜑 باستخدام interpolate_phi
            df_ugolki["𝜑"] = df_ugolki["λ̅"].apply(lambda x: interpolate_phi(x, "Уголки"))
            df_gnut["𝜑"] = df_gnut["λ̅"].apply(lambda x: interpolate_phi(x, "Гнутосварные замкнутые"))
            df_dvutavry["𝜑"] = df_dvutavry["λ̅"].apply(lambda x: interpolate_phi(x, "Двутавры"))

            # حساب A_тр لكل قسم
            for df_part in [df_ugolki, df_gnut, df_dvutavry]:
                df_part["A_тр"] = df_part.apply(calc_A_tr, axis=1)

            # عرض كل جدول فرعي مع إمكانية التعديل
            st.subheader("Таблица 'Уголки'")
            grid_ugolki = AgGrid(df_ugolki, editable=True)
            st.subheader("Таблица 'Гнутосварные замкнутые'")
            grid_gnut = AgGrid(df_gnut, editable=True)
            st.subheader("Таблица 'Двутавры'")
            grid_dvutavry = AgGrid(df_dvutavry, editable=True)

        except Exception as e:
            st.error(f"Ошибка при обработке файла: {e}")
    else:
        st.info("Пожалуйста, загрузите Excel файл для расчёта.")
