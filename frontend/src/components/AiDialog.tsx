import { useEffect, useState } from "react";

export type AiSubmitValues = {
  question: string;
};

type AiDialogProps = {
  alertTitle: string | null;
  error: string | null;
  isSubmitting: boolean;
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (values: AiSubmitValues) => void;
};

const defaultQuestion =
  "Кратко объясни риск для инженера и предложи следующие действия.";

export function AiDialog({
  alertTitle,
  error,
  isSubmitting,
  isOpen,
  onClose,
  onSubmit,
}: AiDialogProps) {
  const [question, setQuestion] = useState(defaultQuestion);

  useEffect(() => {
    if (isOpen) {
      setQuestion(defaultQuestion);
    }
  }, [isOpen]);

  if (!isOpen) {
    return null;
  }

  return (
    <div className="modal-backdrop" role="presentation">
      <form
        className="action-modal ai-modal"
        onSubmit={(event) => {
          event.preventDefault();
          onSubmit({ question });
        }}
      >
        <div className="modal-heading">
          <div>
            <p className="eyebrow">AI-разбор</p>
            <h2>Интерпретация события</h2>
          </div>
          <button className="icon-button" disabled={isSubmitting} onClick={onClose} type="button">
            x
          </button>
        </div>

        <p className="modal-copy">
          Запрос к GigaChat будет выполнен один раз после подтверждения. Событие:{" "}
          <strong>{alertTitle ?? "выбранный сигнал"}</strong>.
        </p>

        <label className="form-field">
          <span>Вопрос к ассистенту</span>
          <textarea
            disabled={isSubmitting}
            onChange={(event) => setQuestion(event.target.value)}
            rows={4}
            value={question}
          />
        </label>

        <div className="ai-token-note">
          Автоматических AI-запросов нет. Токены тратятся только при нажатии кнопки ниже.
        </div>

        {error ? <p className="inline-error">{error}</p> : null}

        <div className="form-actions">
          <button className="ghost-button" disabled={isSubmitting} onClick={onClose} type="button">
            Отмена
          </button>
          <button className="primary-button ai-submit-button" disabled={isSubmitting} type="submit">
            {isSubmitting ? "Запрашиваю..." : "Сформировать AI-разбор"}
          </button>
        </div>
      </form>
    </div>
  );
}
