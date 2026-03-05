import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import calendar

# Настройка страницы
st.set_page_config(
    page_title="Кредитный калькулятор",
    page_icon="💰",
    layout="wide"
)

# Заголовок приложения
st.title("💰 Кредитный калькулятор")
st.markdown("---")

# Боковая панель для ввода данных
with st.sidebar:
    st.header("Параметры кредита")

    # Считывание суммы кредита
    loan_amount = st.number_input(
        "Сумма кредита (₽)",
        min_value=1000.0,
        max_value=100_000_000.0,
        value=1_000_000.0,
        step=10000.0,
        format="%.2f"
    )

    # Считывание процентной ставки
    interest_rate = st.number_input(
        "Процентная ставка (% годовых)",
        min_value=0.1,
        max_value=100.0,
        value=10.0,
        step=0.1,
        format="%.1f"
    )

    # Считывание срока кредита
    loan_term = st.number_input(
        "Срок кредита (месяцев)",
        min_value=1,
        max_value=360,
        value=12,
        step=1
    )

    # Тип платежа
    payment_type = st.radio(
        "Тип платежа",
        ["Аннуитетный", "Дифференцированный"],
        index=0,
        help="Аннуитетный - равные платежи, Дифференцированный - уменьшающиеся"
    )

    # Дополнительно: дата первого платежа
    use_dates = st.checkbox("Учитывать даты платежей", value=True)
    if use_dates:
        first_payment_date = st.date_input(
            "Дата первого платежа",
            value=datetime.now().date().replace(day=1) + timedelta(days=32)
        )

    st.markdown("---")
    calculate_button = st.button("Рассчитать кредит", type="primary", use_container_width=True)

# Основная область
if calculate_button:
    # Валидация входных данных
    errors = []
    if loan_amount <= 0:
        errors.append("❌ Сумма кредита должна быть положительной")
    if interest_rate <= 0:
        errors.append("❌ Процентная ставка должна быть положительной")
    if loan_term <= 0:
        errors.append("❌ Срок кредита должен быть положительным")

    # Обработка ошибок
    if errors:
        for error in errors:
            st.error(error)
        st.stop()

    # Преобразование процентной ставки в месячную
    monthly_rate = interest_rate / 100 / 12

    # Расчеты в зависимости от типа платежа
    if payment_type == "Аннуитетный":
        # Расчет аннуитетного платежа
        if monthly_rate == 0:
            monthly_payment = loan_amount / loan_term
        else:
            monthly_payment = loan_amount * (monthly_rate * (1 + monthly_rate) ** loan_term) / (
                        (1 + monthly_rate) ** loan_term - 1)

        # Создание графика платежей
        schedule = []
        remaining_balance = loan_amount

        for month in range(1, loan_term + 1):
            # Процентная часть
            interest_payment = remaining_balance * monthly_rate
            # Долговая часть
            principal_payment = monthly_payment - interest_payment

            # Корректировка последнего платежа
            if month == loan_term:
                principal_payment = remaining_balance
                monthly_payment = principal_payment + interest_payment

            # Обновление остатка
            remaining_balance -= principal_payment

            # Добавление строки в график
            schedule.append({
                "Месяц": month,
                "Остаток на начало": remaining_balance + principal_payment,
                "Ежемесячный платеж": monthly_payment,
                "Процентная часть": interest_payment,
                "Долговая часть": principal_payment,
                "Остаток на конец": max(0, remaining_balance)
            })

            if remaining_balance <= 0:
                break

    else:  # Дифференцированный платеж
        # Основная часть долга (фиксированная)
        principal_part = loan_amount / loan_term

        # Создание графика платежей
        schedule = []
        remaining_balance = loan_amount

        for month in range(1, loan_term + 1):
            # Процентная часть на остаток
            interest_payment = remaining_balance * monthly_rate
            # Текущий платеж
            current_payment = principal_part + interest_payment

            # Добавление строки в график
            schedule.append({
                "Месяц": month,
                "Остаток на начало": remaining_balance,
                "Ежемесячный платеж": current_payment,
                "Процентная часть": interest_payment,
                "Долговая часть": principal_part,
                "Остаток на конец": remaining_balance - principal_part
            })

            # Обновление остатка
            remaining_balance -= principal_part

    # Создание DataFrame
    df = pd.DataFrame(schedule)

    # Добавление дат, если выбрано
    if use_dates and 'first_payment_date' in locals():
        dates = []
        current_date = first_payment_date
        for _ in range(len(df)):
            dates.append(current_date.strftime("%d.%m.%Y"))
            # Переход к следующему месяцу
            next_month = current_date.month + 1
            next_year = current_date.year
            if next_month > 12:
                next_month = 1
                next_year += 1
            last_day = calendar.monthrange(next_year, next_month)[1]
            current_date = current_date.replace(year=next_year, month=next_month, day=min(current_date.day, last_day))

        df.insert(1, "Дата платежа", dates)

    # Форматирование DataFrame для отображения
    display_df = df.copy()
    for col in display_df.columns:
        if col not in ["Месяц", "Дата платежа"]:
            display_df[col] = display_df[col].apply(lambda x: f"{x:,.2f} ₽")

    # Вывод результатов
    st.success("✅ Расчет выполнен успешно!")

    # Итоговая информация
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(
            "Общая сумма выплат",
            f"{df['Ежемесячный платеж'].sum():,.2f} ₽"
        )
    with col2:
        st.metric(
            "Переплата по кредиту",
            f"{(df['Ежемесячный платеж'].sum() - loan_amount):,.2f} ₽"
        )
    with col3:
        st.metric(
            "Первый/последний платеж",
            f"{df['Ежемесячный платеж'].iloc[0]:,.2f} ₽ / {df['Ежемесячный платеж'].iloc[-1]:,.2f} ₽"
        )

    # График платежей
    st.subheader("📊 График платежей")

    # Использование expander для дополнительной информации
    with st.expander("Показать детальную таблицу"):
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Месяц": st.column_config.NumberColumn("№"),
                "Дата платежа": st.column_config.TextColumn("Дата"),
                "Остаток на начало": st.column_config.TextColumn("Остаток на начало"),
                "Ежемесячный платеж": st.column_config.TextColumn("Платеж"),
                "Процентная часть": st.column_config.TextColumn("Проценты"),
                "Долговая часть": st.column_config.TextColumn("Тело кредита"),
                "Остаток на конец": st.column_config.TextColumn("Остаток на конец")
            }
        )

    # Визуализация платежей
    st.subheader("📈 Динамика платежей")

    chart_data = df[["Месяц", "Долговая часть", "Процентная часть"]].copy()
    chart_data = chart_data.melt(id_vars=["Месяц"], var_name="Тип", value_name="Сумма")

    st.area_chart(
        chart_data.pivot(index="Месяц", columns="Тип", values="Сумма"),
        use_container_width=True,
        color=["#00FF00", "#FF0000"]
    )

    # Дополнительная информация
    if payment_type == "Дифференцированный":
        st.info("💡 При дифференцированных платежах общая переплата меньше, но первые платежи выше.")

    # Кнопка пересчета
    if st.button("Новый расчет", use_container_width=True):
        st.rerun()

else:
    # Приветственное сообщение при первом запуске
    st.info("👈 Введите параметры кредита в боковой панели и нажмите 'Рассчитать кредит'")

    # Пример расчета для демонстрации
    with st.expander("Посмотреть пример расчета"):
        st.write("""
        **Пример расчета для:**
        - Сумма: 1 000 000 ₽
        - Ставка: 10%
        - Срок: 12 месяцев
        - Тип: Аннуитетный

        Ежемесячный платеж: ≈ 87 915 ₽
        Переплата: ≈ 54 985 ₽
        """)
