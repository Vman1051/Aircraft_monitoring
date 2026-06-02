import { useEffect, useState } from "react";

import type { Task } from "../types";

export type TaskCompletionSubmitValues = {
  result: string;
  sourceResolution: string;
  actor: string;
  comment: string;
};

type TaskCompletionDialogProps = {
  task: Task | null;
  error: string | null;
  isSubmitting: boolean;
  onClose: () => void;
  onSubmit: (values: TaskCompletionSubmitValues) => void;
};

const SOURCE_RESOLUTION_TASK_ONLY = "task_only";
const SOURCE_RESOLUTION_CLOSE_FAILURE = "close_failure";

export function TaskCompletionDialog({
  task,
  error,
  isSubmitting,
  onClose,
  onSubmit,
}: TaskCompletionDialogProps) {
  const [values, setValues] = useState<TaskCompletionSubmitValues>({
    result: "",
    sourceResolution: SOURCE_RESOLUTION_TASK_ONLY,
    actor: "",
    comment: "",
  });

  useEffect(() => {
    if (task) {
      setValues({
        result: "",
        sourceResolution: SOURCE_RESOLUTION_TASK_ONLY,
        actor: "",
        comment: "",
      });
    }
  }, [task]);

  if (!task) {
    return null;
  }

  const canCloseFailure = task.source_table === "failure_events";
  const resultMissing = values.result.trim().length < 3;

  return (
    <div className="modal-backdrop" role="presentation">
      <form
        className="action-modal task-completion-modal"
        onSubmit={(event) => {
          event.preventDefault();
          if (!resultMissing) {
            onSubmit(values);
          }
        }}
      >
        <div className="modal-heading">
          <div>
            <p className="eyebrow">Завершение работы</p>
            <h2>Зафиксировать результат</h2>
          </div>
          <button className="icon-button" disabled={isSubmitting} onClick={onClose} type="button">
            x
          </button>
        </div>

        <p className="modal-copy">
          Завершение задачи фиксирует выполненную работу. Если задача связана с отказом,
          можно отдельно закрыть исходный отказ, но только если инженер считает проблему устраненной.
        </p>

        <div className="field-stack">
          <label className="form-field">
            <span>Результат работы *</span>
            <textarea
              disabled={isSubmitting}
              onChange={(event) => setValues({ ...values, result: event.target.value })}
              placeholder="Например: выполнена диагностика, неисправность не воспроизводится, повторный осмотр без замечаний."
              rows={5}
              value={values.result}
            />
            <small>Этот текст попадет в задачу и журнал действий.</small>
          </label>

          <section className="resolution-box">
            <strong>Что сделать с исходным событием?</strong>
            <label className="resolution-option">
              <input
                checked={values.sourceResolution === SOURCE_RESOLUTION_TASK_ONLY}
                disabled={isSubmitting}
                name="sourceResolution"
                onChange={() => setValues({ ...values, sourceResolution: SOURCE_RESOLUTION_TASK_ONLY })}
                type="radio"
              />
              <span>
                Завершить только задачу
                <small>Исходный сигнал или отказ останется активным для дальнейшего решения.</small>
              </span>
            </label>

            {canCloseFailure ? (
              <label className="resolution-option">
                <input
                  checked={values.sourceResolution === SOURCE_RESOLUTION_CLOSE_FAILURE}
                  disabled={isSubmitting}
                  name="sourceResolution"
                  onChange={() => setValues({ ...values, sourceResolution: SOURCE_RESOLUTION_CLOSE_FAILURE })}
                  type="radio"
                />
                <span>
                  Завершить задачу и закрыть отказ
                  <small>Будет изменен статус связанного отказа в таблице failure_events.</small>
                </span>
              </label>
            ) : (
              <p className="muted">
                Для источника {task.source_table} автоматическое закрытие не выполняется:
                задача фиксирует работу, а решение по сигналу принимается отдельно.
              </p>
            )}
          </section>

          <div className="form-split">
            <label className="form-field">
              <span>Исполнитель</span>
              <input
                disabled={isSubmitting}
                onChange={(event) => setValues({ ...values, actor: event.target.value })}
                placeholder="Например: инженер смены"
                value={values.actor}
              />
            </label>

            <label className="form-field">
              <span>Комментарий</span>
              <input
                disabled={isSubmitting}
                onChange={(event) => setValues({ ...values, comment: event.target.value })}
                placeholder="Необязательно"
                value={values.comment}
              />
            </label>
          </div>
        </div>

        {error ? <p className="inline-error">{error}</p> : null}

        <div className="form-actions">
          <button className="ghost-button" disabled={isSubmitting} onClick={onClose} type="button">
            Отмена
          </button>
          <button className="primary-button" disabled={isSubmitting || resultMissing} type="submit">
            {isSubmitting ? "Завершаю..." : "Завершить работу"}
          </button>
        </div>
      </form>
    </div>
  );
}
