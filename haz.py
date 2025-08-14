import streamlit as st
import matplotlib.pyplot as plt
import pandas as pd
import math

st.title("رسم فيرما Warren مع ترقيم العناصر، العقد والمقاسات")

# إدخال البيانات
num_spans = st.number_input("عدد الفتحات", min_value=2, value=4)
span_length = st.number_input("طول الفتحة الواحدة (متر)", min_value=1.0, value=5.0)
height = st.number_input("ارتفاع الفيرما (متر)", min_value=0.1, value=2.0)

def distance(p1, p2):
    return math.sqrt((p2[0]-p1[0])**2 + (p2[1]-p1[1])**2)

def draw_warren_truss(n, l, h):
    fig, ax = plt.subplots(figsize=(n * 2.0, 6))
    element_counter = 0
    node_counter = 0

    y_shift = 1.5  # رفع الفيرما للأعلى

    # العقد
    bottom_nodes = [(i * l, 0 + y_shift) for i in range(n + 1)]
    top_nodes = [(i * l, h + y_shift) for i in range(n + 1)]

    # رسم العقد + ترقيمها
    for (x, y) in bottom_nodes:
        ax.plot(x, y, 'ko')
        ax.text(x, y - 0.4, f'N{node_counter}', fontsize=9, ha='center', color='black')
        node_counter += 1

    for (x, y) in top_nodes:
        ax.plot(x, y, 'ko')
        ax.text(x, y + 0.4, f'N{node_counter}', fontsize=9, ha='center', color='black')
        node_counter += 1

    # قائمة لتخزين بيانات العناصر (رقم العنصر، عقد البداية والنهاية، والطول)
    elements_data = []

    # الوتد السفلي والعلوي
    for i in range(n):
        # سفلي
        x1, y1 = bottom_nodes[i]
        x2, y2 = bottom_nodes[i + 1]
        ax.plot([x1, x2], [y1, y2], 'r')
        length = distance((x1, y1), (x2, y2))
        ax.text((x1 + x2)/2, y1 - 0.2, f'E{element_counter}', fontsize=9, color='red', ha='center')
        elements_data.append((f'E{element_counter}', f'N{i}', f'N{i+1}', f"{length:.2f} م"))
        element_counter += 1

        # علوي
        x1, y1 = top_nodes[i]
        x2, y2 = top_nodes[i + 1]
        ax.plot([x1, x2], [y1, y2], 'r')
        length = distance((x1, y1), (x2, y2))
        ax.text((x1 + x2)/2, y1 + 0.2, f'E{element_counter}', fontsize=9, color='red', ha='center')
        elements_data.append((f'E{element_counter}', f'N{n+1+i}', f'N{n+1+i+1}', f"{length:.2f} م"))
        element_counter += 1

    # الأعمدة الرأسية
    for i in range(n + 1):
        x1, y1 = bottom_nodes[i]
        x2, y2 = top_nodes[i]
        ax.plot([x1, x2], [y1, y2], 'g')
        length = distance((x1, y1), (x2, y2))
        ax.text(x1 + 0.2, (y1 + y2)/2, f'E{element_counter}', fontsize=9, color='green')
        elements_data.append((f'E{element_counter}', f'N{i}', f'N{n+1+i}', f"{length:.2f} م"))
        element_counter += 1

    # القطريات
    for i in range(n):
        if i % 2 == 0:
            x1, y1 = bottom_nodes[i]
            x2, y2 = top_nodes[i + 1]
            start_node = f'N{i}'
            end_node = f'N{n+1+i+1}'
        else:
            x1, y1 = top_nodes[i]
            x2, y2 = bottom_nodes[i + 1]
            start_node = f'N{n+1+i}'
            end_node = f'N{i+1}'

        ax.plot([x1, x2], [y1, y2], 'b')
        length = distance((x1, y1), (x2, y2))
        ax.text((x1 + x2)/2 - 0.3, (y1 + y2)/2, f'E{element_counter}', fontsize=9, color='blue')
        elements_data.append((f'E{element_counter}', start_node, end_node, f"{length:.2f} م"))
        element_counter += 1

    # ضبط الحدود والإعدادات
    total_length = n * l
    ax.set_xlim(-3, total_length + 3)
    ax.set_ylim(-2, h + y_shift + 2)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title("Warren Truss مع ترقيم العناصر والعقد", fontsize=14)
    st.pyplot(fig)

    # عرض جدول العناصر والعقد والمقاسات تحت الرسم
    df = pd.DataFrame(elements_data, columns=["رقم العنصر", "نقطة البداية", "نقطة النهاية", "طول العنصر"])
    st.table(df)

# زر التنفيذ
if st.button("ارسم الفيرما"):
    draw_warren_truss(num_spans, span_length, height)
