import { useEffect, useState } from "react";

import type { AvailableAction } from "../types";

export type ActionSubmitValues = {
  actor: string;
  comment: string;
  result: string;
  completedDate: string;
};

type ActionDialogProps = {
  action: AvailableAction | null;
  alertTitle: string | null;
  error: string | null;
  isSubmitting: boolean;
  onClose: () => void;
  onSubmit: (values: ActionSubmitValues) => void;
};

const emptyValues: ActionSubmitValues = {
  actor: "",
  comment: "",
  result: "",
  completedDate: "",
};

export function ActionDialog({
  action,
  alertTitle,
  error,
  isSubmitting,
  onClose,
  onSubmit,
}: ActionDialogProps) {
  const [values, setValues] = useState<ActionSubmitValues>(emptyValues);

  useEffect(() => {
    setValues(emptyValues);
  }, [action]);

  if (!action) {
    return null;
  }

  const isResultMissing = action.requires_result && !values.result.trim();

  return (
    <div className="modal-backdrop" role="presentation">
      <form
        className="action-modal"
        onSubmit={(event) => {
          event.preventDefault();
          if (!isResultMissing) {
            onSubmit(values);
          }
        }}
      >
        <div className="modal-heading">
          <div>
            <p className="eyebrow">Подтверждение workflow</p>
            <h2>{action.label}</h2>
          </div>
          <button className="icon-button" disabled={isSubmitting} onClick={onClose} type="button">
            x
          </button>
        </div>

        <p className="modal-copy">
          Будет изменён статус события: <strong>{alertTitle ?? "выбранный сигнал"}</strong>.
          Действие попадёт в журнал аудита.
        </p>

        <div className="field-stack">
          <label className="form-field">
            <span>Исполнитель</span>
            <input
              autoComplete="name"
              disabled={isSubmitting}
              onChange={(event) => setValues({ ...values, actor: event.target.value })}
              placeholder="Например: инженер АТБ"
              value={values.actor}
            />
          </label>

          {action.supports_comment ? (
            <label className="form-field">
              <span>Комментарий</span>
              <textarea
                disabled={isSubmitting}
                onChange={(event) => setValues({ ...values, comment: event.target.value })}
                placeholder="Коротко опишите причину изменения статуса"
                rows={3}
                value={values.comment}
              />
            </label>
          ) : null}

          {action.requires_result ? (
            <>
              <label className="form-field">
                <span>Результат работ *</span>
                <textarea
                  disabled={isSubmitting}
                  onChange={(event) => setValues({ ...values, result: event.target.value })}
                  placeholder="Например: выполнена замена фильтра, повторная диагностика без замечаний"
                  rows={4}
                  value={values.result}
                />
              </label>

              <label className="form-field">
                <span>Дата выполнения</span>
                <input
                  disabled={isSubmitting}
                  onChange={(event) => setValues({ ...values, completedDate: event.target.value })}
                  type="date"
                  value={values.completedDate}
                />
                <small>Если оставить пустым, backend поставит текущую дату.</small>
              </label>
            </>
          ) : null}
        </div>

        {error ? <p className="inline-error">{error}</p> : null}

        <div className="form-actions">
          <button className="ghost-button" disabled={isSubmitting} onClick={onClose} type="button">
            Отмена
          </button>
          <button className="primary-button" disabled={isSubmitting || isResultMissing} type="submit">
            {isSubmitting ? "Выполняю..." : "Подтвердить"}
          </button>
        </div>
      </form>
    </div>
  );
}
