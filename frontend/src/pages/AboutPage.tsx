export function AboutPage() {
  return (
    <>
      <section className="page-header about-hero">
        <p className="eyebrow">О системе</p>
        <h1>Интеллектуальный мониторинг технического состояния</h1>
        <p>
          Прототип объединяет эксплуатационные данные, телеметрию FD001, прогноз RUL,
          очередь сигналов, задачи инженера и AI-разбор событий.
        </p>
      </section>

      <section className="about-grid">
        <article className="about-card about-card-wide">
          <p className="eyebrow">Контур работы</p>
          <h2>От данных к действию</h2>
          <div className="about-flow">
            <span>Телеметрия</span>
            <span>RUL-прогноз</span>
            <span>Сигнал</span>
            <span>AI-разбор</span>
            <span>Задача</span>
            <span>Аудит</span>
          </div>
        </article>

        <article className="about-card">
          <p className="eyebrow">Данные</p>
          <h2>FD001</h2>
          <p>
            Для демонстрации используется сценарий NASA C-MAPSS FD001: один режим эксплуатации
            и один тип деградации двигателя. Это позволяет показать полный цикл мониторинга
            без перегруза несколькими режимами отказов.
          </p>
        </article>

        <article className="about-card">
          <p className="eyebrow">Прогноз</p>
          <h2>RUL и ошибка</h2>
          <p>
            RUL показывает оценку остаточного ресурса в циклах. Для сохранённых прогнозов
            рассчитывается prediction_error, поэтому система отображает не только прогноз,
            но и качество baseline-модели.
          </p>
        </article>

        <article className="about-card">
          <p className="eyebrow">AI</p>
          <h2>GigaChat</h2>
          <p>
            AI-разбор выполняется только по кнопке оператора. Ответ сохраняется и может быть
            использован при создании задачи, но не заменяет инженерное решение.
          </p>
        </article>

        <article className="about-card">
          <p className="eyebrow">Workflow</p>
          <h2>Работы и аудит</h2>
          <p>
            Сигналы можно связывать с задачами. Завершение задачи фиксирует результат,
            а значимые изменения статусов записываются в журнал действий.
          </p>
        </article>
      </section>
    </>
  );
}
