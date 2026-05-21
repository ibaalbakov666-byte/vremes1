import pandas as pd
import matplotlib.pyplot as plt
import io
from db_handler import get_all_logs

def generate_insights(user_id: int) -> str:
    """Анализирует данные и возвращает текстовые выводы."""
    logs = get_all_logs(user_id)
    
    if not logs:
        return "Недостаточно данных для анализа. Заполни хотя бы 3-5 дней."

    df = pd.DataFrame(logs, columns=['id', 'user_id', 'date', 'mood', 'work', 'sleep', 'comment', 'created'])
    
    if len(df) < 3:
        return "Нужно больше данных для точных выводов!"

    insights = []
    
    avg_mood = df['mood'].mean()
    insights.append(f"🌟 Твое среднее настроение: {avg_mood:.1f}/5")

    corr_sleep_mood = df['sleep'].corr(df['mood'])
    if abs(corr_sleep_mood) > 0.5:
        if corr_sleep_mood > 0:
            insights.append("💤 Замечена связь: чем больше ты спишь, тем лучше настроение.")
        else:
            insights.append("💤 Интересно: чем больше ты спишь, тем хуже настроение.")
    else:
        insights.append("💤 Явной связи между сном и настроением пока не видно.")

    corr_work_mood = df['work'].corr(df['mood'])
    if abs(corr_work_mood) > 0.5:
        if corr_work_mood > 0:
            insights.append("📚 Продуктивная работа поднимает тебе настроение!")
        else:
            insights.append("📚 Много работы снижает твое настроение. Береги себя!")
    
    return "\n".join(insights)

def plot_mood_trend(user_id: int):
    """Строит график настроения."""
    logs = get_all_logs(user_id)
    if not logs:
        return None

    df = pd.DataFrame(logs, columns=['id', 'user_id', 'date', 'mood', 'work', 'sleep', 'comment', 'created'])
    
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date')

    plt.figure(figsize=(10, 5))
    plt.plot(df['date'], df['mood'], marker='o', linestyle='-', color='b', label='Настроение')
    plt.fill_between(df['date'], df['mood'], alpha=0.2)
    plt.title('Динамика настроения')
    plt.xlabel('Дата')
    plt.ylabel('Оценка (1-5)')
    plt.ylim(0, 6)
    plt.grid(True)
    plt.legend()

    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)
    plt.close()
    
    return buf