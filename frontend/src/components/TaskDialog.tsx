import { useEffect, useState } from "react";

export type TaskSubmitValues = {
  title: string;
  description: string;
  priority: string;
  assignedTo: string;
  createdBy: string;
  dueDate: string;
};

type TaskDialogProps = {
  defaultTitle: string;
  defaultDescription: string;
  defaultPriority: string;
  error: string | null;
  isOpen: boolean;
  isSubmitting: boolean;
  onClose: () => void;
  onSubmit: (values: TaskSubmitValues) => void;
};

const priorities = ["Средний", "Высокий", "Критический", "Низкий"];

export function TaskDialog({
  defaultTitle,
  defaultDescription,
  defaultPriority,
  error,
  isOpen,
  isSubmitting,
  onClose,
  onSubmit,
}: TaskDialogProps) {
  const [values, setValues] = useState<TaskSubmitValues>({
    title: defaultTitle,
    description: defaultDescription,
    priority: defaultPriority,
    assignedTo: "",
    createdBy: "",
    dueDate: "",
  });

  useEffect(() => {
    if (isOpen) {
      setValues({
        title: defaultTitle,
        description: defaultDescription,
        priority: defaultPriority,
        assignedTo: "",
        createdBy: "",
        dueDate: "",
      });
    }
  }, [defaultDescription, defaultPriority, defaultTitle, isOpen]);

  if (!isOpen) {
    return null;
  }

  const isTitleMissing = !values.title.trim();

  return (
    <div className="modal-backdrop" role="presentation">
      <form
        className="action-modal task-modal"
        onSubmit={(event) => {
          event.preventDefault();
          if (!isTitleMissing) {
            onSubmit(values);
          }
        }}
      >
        <div className="modal-heading">
          <div>
            <p className="eyebrow">Рабочий процесс</p>
            <h2>Создать задачу</h2>
          </div>
          <button className="icon-button" disabled={isSubmitting} onClick={onClose} type="button">
            x
          </button>
        </div>

        <p className="modal-copy">
          Задача будет связана с текущим сигналом и, если есть, с сохранённым AI-разбором.
        </p>

        <div className="field-stack">
          <label className="form-field">
            <span>Название *</span>
            <input
              disabled={isSubmitting}
              onChange={(event) => setValues({ ...values, title: event.target.value })}
              value={values.title}
            />
          </label>

          <label className="form-field">
            <span>Описание</span>
            <textarea
              disabled={isSubmitting}
              onChange={(event) => setValues({ ...values, description: event.target.value })}
              rows={5}
              value={values.description}
            />
          </label>

          <div className="form-split">
            <label className="form-field">
              <span>Приоритет</span>
              <select
                disabled={isSubmitting}
                onChange={(event) => setValues({ ...values, priority: event.target.value })}
                value={values.priority}
              >
                {priorities.map((priority) => (
                  <option key={priority} value={priority}>
                    {priority}
                  </option>
                ))}
              </select>
            </label>

            <label className="form-field">
              <span>Срок</span>
              <input
                disabled={isSubmitting}
                onChange={(event) => setValues({ ...values, dueDate: event.target.value })}
                type="date"
                value={values.dueDate}
              />
            </label>
          </div>

          <div className="form-split">
            <label className="form-field">
              <span>Исполнитель</span>
              <input
                disabled={isSubmitting}
                onChange={(event) => setValues({ ...values, assignedTo: event.target.value })}
                placeholder="Например: инженер смены"
                value={values.assignedTo}
              />
            </label>

            <label className="form-field">
              <span>Автор</span>
              <input
                disabled={isSubmitting}
                onChange={(event) => setValues({ ...values, createdBy: event.target.value })}
                placeholder="Например: оператор"
                value={values.createdBy}
              />
            </label>
          </div>
        </div>

        {error ? <p className="inline-error">{error}</p> : null}

        <div className="form-actions">
          <button className="ghost-button" disabled={isSubmitting} onClick={onClose} type="button">
            Отмена
          </button>
          <button className="primary-button" disabled={isSubmitting || isTitleMissing} type="submit">
            {isSubmitting ? "Создаю..." : "Создать задачу"}
          </button>
        </div>
      </form>
    </div>
  );
}
