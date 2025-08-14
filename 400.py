import streamlit as st
import pandas as pd
from io import BytesIO

st.title("📐 Расчёт фермы из нескольких элементов")
st.sidebar.title("Меню")

show_truss_calc = st.sidebar.checkbox("Расчёт фермы из нескольких элементов")

if show_truss_calc:
    uploaded_file = st.sidebar.file_uploader("Загрузить Excel файл", type=["xlsx"])

    if uploaded_file:
        st.success("✅ Файл успешно загружен!")

        try:
            df_excel = pd.read_excel(uploaded_file)
            st.subheader("📋 Загруженные данные:")
            st.dataframe(df_excel)

            if "N (КН)" not in df_excel.columns:
                st.error("❌ В загруженном файле отсутствует столбец 'N (КН)'.")
            else:
                cols_to_keep = [0, 6]
                cols_to_keep = [i for i in cols_to_keep if i < len(df_excel.columns)]
                df_filtered = df_excel.iloc[:, cols_to_keep].copy()

                df_filtered["N (КН)"] = df_excel["N (КН)"].fillna(0)
                df_filtered = df_filtered.fillna(0)
                df_filtered.iloc[:, 1:] = df_filtered.iloc[:, 1:].apply(pd.to_numeric, errors='coerce').fillna(0)

                def calc_work_on(n):
                    return "сжатие" if n < 0 else "растяжение"

                df_filtered["Работать на ?"] = df_filtered["N (КН)"].apply(calc_work_on)
                target_col = df_filtered.columns[1]
                df_filtered["abs_val"] = df_filtered[target_col].abs()
                idx_max = df_filtered.groupby(df_filtered.columns[0])["abs_val"].idxmax()
                df_final = df_filtered.loc[idx_max].reset_index(drop=True)
                df_final.drop(columns=["abs_val"], inplace=True)

                profile_columns = {
                    "Двутавры": [
                        "Тип профиля", "Сталь","Ry", "Работать на ?" , "Название предмета",
                        "Геометрическая длина l, СМ", "Расчетные длины в плоскости lx,ef, СМ",
                        "из плоскости ly,ef, СМ", "γc", "λ", "λ̅", "Е", "𝜑", "A_тр", "Сечения",
                        "h", "b", "t", "A,см2", "ix", "iy", "λx", "λy", "λmax", "λ ̅max",
                        "𝜑е", "α", "Проверка ?", "λu", "Проверка гибкость?"
                    ],
                    "Гнутосварные замкнутые": [
                        "Тип профиля", "Сталь", "Работать на ?", "λ̅", "Ry", "Название предмета",
                        "Геометрическая длина l, СМ", "Расчетные длины в плоскости lx,ef, СМ",
                        "из плоскости ly,ef, СМ", "γc", "λ", "Е", "𝜑", "A_тр", "Сечения",
                        "b", "t", "A,см2", "ix", "iy", "λx", "λy", "λmax", "λ ̅max",
                        "𝜑е", "α", "Проверка ?", "λu", "Проверка гибкость?"
                    ],
                    "Уголки": [
                        "Тип профиля",  "Работать на ?","Название предмета","Сталь",  "Ry", 
                        "Геометрическая длина l, СМ", "Расчетные длины в плоскости lx,ef, СМ",
                        "из плоскости ly,ef, СМ", "γc", "λ","λ̅", "Е", "𝜑", "A_тр", "A_тр(1-уголка)",
                        "толщина фасонка" , "Сечения", "A,см2","h","b","t", "ix", "iy,8", "iy,10","iy,12","iy,14", "λx", "λy", "λmax",
                        "λ ̅max", "𝜑е", "α", "Проверка ?", "λu", "Проверка гибкость?"
                    ]
                }

                columns_modifications = {
                    "Двутавры": {
                        "remove": ["iy,8", "iy,10","iy,12", "iy,14","толщина фасонка"]
                    },
                    "Гнутосварные замкнутые": {
                        "remove": ["iy,8", "iy,10","iy,12", "iy,14","толщина фасонка","h"]
                    },
                    "Уголки": {
                        "remove": ["iy", "h","b","t"]
                    }
                }

                default_profile = "Уголки"
                column_names = profile_columns[default_profile]

                num_extra_cols = len(column_names) - 1
                for i in range(num_extra_cols):
                    col_name = column_names[i + 1]
                    if col_name not in df_final.columns:
                        df_final[col_name] = 0.0

                df_final.insert(1, "Тип профиля", default_profile)

                column_config = {
                    "Тип профиля": st.column_config.SelectboxColumn(
                        label="Тип профиля",
                        options=list(profile_columns.keys()),
                        required=True
                    )
                }

                st.subheader("✏️ Изменяемая таблица (с дополнительными столбцами):")
                edited_df = st.data_editor(
                    df_final,
                    use_container_width=True,
                    num_rows="dynamic",
                    column_config=column_config
                )

                unique_profiles = edited_df["Тип профиля"].unique()
                st.subheader("📑 Разделённые таблицы по типу профиля:")

                separated_tables = {}

                sections_options_map = {
                    "Двутавры": ["Двутавр 1", "Двутавр 2", "Двутавр 3"],
                    "Гнутосварные замкнутые": ["Гнутосварка A", "Гнутосварка B"],
                    "Уголки": ["Уголок X", "Уголок Y", "Уголок Z"]
                }

                for profile in unique_profiles:
                    filtered_table = edited_df[edited_df["Тип профиля"] == profile].copy()

                    # أضف عمود "Сечения" لو مش موجودادمج
                    if "Сечения" not in filtered_table.columns:
                        filtered_table["Сечения"] = sections_options_map.get(profile, ["Выбор"])[0]

                    mods = columns_modifications.get(profile, {})
                    for col in mods.get("add", []):
                        if col not in filtered_table.columns:
                            filtered_table[col] = 0.0

                    for col in mods.get("remove", []):
                        if col in filtered_table.columns:
                            filtered_table.drop(columns=[col], inplace=True)

                    st.markdown(f"### 🔹 Тип профиля: `{profile}`")

                    column_config_sub = {
                        "Сечения": st.column_config.SelectboxColumn(
                            label="Сечения",
                            options=sections_options_map.get(profile, ["Выбор"]),
                            required=True
                        )
                    }

                    edited_table = st.data_editor(
                        filtered_table,
                        key=f"editable_{profile}",
                        use_container_width=True,
                        num_rows="dynamic",
                        column_config=column_config_sub
                    )

                    separated_tables[profile] = edited_table

                def export_multiple_tables(tables_dict):
                    output = BytesIO()
                    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
                        for name, table in tables_dict.items():
                            table.to_excel(writer, sheet_name=str(name)[:40], index=False)
                    return output.getvalue()

                excel_all = export_multiple_tables(separated_tables)

                st.download_button(
                    label="⬇️ Скачать все таблицы по типу профиля (Excel)",
                    data=excel_all,
                    file_name="таблицы_по_типу_профиля.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

        except Exception as e:
            st.error(f"❌ Произошла ошибка при обработке файла: {e}")
    else:
        st.info("📁 Пожалуйста, загрузите Excel файл для продолжения.")
else:
    st.info("🔧 Включите опцию в боковом меню для расчёта фермы.")
