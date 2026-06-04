import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import { createUser, fetchUsers } from "../api";
import type { User, UserRole } from "../types";


export function AboutPage({ currentUser }: { currentUser: User }) {
  const [users, setUsers] = useState<User[]>([]);
  const [username, setUsername] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<UserRole>("viewer");
  const [isUsersLoading, setIsUsersLoading] = useState(false);
  const [isCreating, setIsCreating] = useState(false);
  const [usersError, setUsersError] = useState<string | null>(null);
  const [usersNotice, setUsersNotice] = useState<string | null>(null);
  const isAdmin = currentUser.role === "admin";

  useEffect(() => {
    if (!isAdmin) {
      return;
    }

    let ignore = false;

    async function loadUsers() {
      try {
        setIsUsersLoading(true);
        setUsersError(null);
        const nextUsers = await fetchUsers();
        if (!ignore) {
          setUsers(nextUsers);
        }
      } catch (error) {
        if (!ignore) {
          setUsersError(error instanceof Error ? error.message : "Не удалось загрузить пользователей");
        }
      } finally {
        if (!ignore) {
          setIsUsersLoading(false);
        }
      }
    }

    void loadUsers();

    return () => {
      ignore = true;
    };
  }, [isAdmin]);

  async function handleCreateUser(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    try {
      setIsCreating(true);
      setUsersError(null);
      setUsersNotice(null);
      const user = await createUser({
        username: username.trim(),
        password,
        full_name: fullName.trim() || undefined,
        role,
        is_active: true,
      });
      setUsers((items) => [...items, user].sort((left, right) => left.user_id - right.user_id));
      setUsername("");
      setFullName("");
      setPassword("");
      setRole("viewer");
      setUsersNotice(`Пользователь ${user.username} создан.`);
    } catch (error) {
      setUsersError(error instanceof Error ? error.message : "Не удалось создать пользователя");
    } finally {
      setIsCreating(false);
    }
  }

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

        <article className="about-card about-card-wide">
          <p className="eyebrow">Доступ</p>
          <h2>Роли пользователей</h2>
          <div className="role-grid">
            <RoleCard title="Наблюдатель" role="viewer" text="Видит панели, сигналы, аналитику и журнал без изменения данных." />
            <RoleCard title="Инженер" role="operator" text="Создаёт задачи, закрывает workflow, запускает AI-разборы и сохраняет прогнозы." />
            <RoleCard title="Администратор" role="admin" text="Делает всё вышеперечисленное и управляет учетными записями." />
          </div>
        </article>

        {isAdmin ? (
          <article className="about-card about-card-wide user-admin-panel">
            <div className="panel-heading compact">
              <div>
                <p className="eyebrow">Admin</p>
                <h2>Пользователи системы</h2>
              </div>
              <span className="count-chip">{users.length}</span>
            </div>

            {usersError ? <p className="inline-error">{usersError}</p> : null}
            {usersNotice ? <p className="success-inline">{usersNotice}</p> : null}

            <div className="user-admin-layout">
              <div className="user-list">
                {isUsersLoading ? (
                  <p className="muted">Загружаем пользователей...</p>
                ) : (
                  users.map((user) => (
                    <article className="user-row-card" key={user.user_id}>
                      <div>
                        <strong>{user.full_name ?? user.username}</strong>
                        <span>@{user.username}</span>
                      </div>
                      <b>{roleLabel(user.role)}</b>
                    </article>
                  ))
                )}
              </div>

              <form className="user-create-form" onSubmit={handleCreateUser}>
                <h3>Создать аккаунт</h3>
                <label className="form-field">
                  <span>Логин</span>
                  <input onChange={(event) => setUsername(event.target.value)} required value={username} />
                </label>
                <label className="form-field">
                  <span>Имя</span>
                  <input onChange={(event) => setFullName(event.target.value)} value={fullName} />
                </label>
                <label className="form-field">
                  <span>Пароль</span>
                  <input
                    minLength={6}
                    onChange={(event) => setPassword(event.target.value)}
                    required
                    type="password"
                    value={password}
                  />
                </label>
                <label className="form-field">
                  <span>Роль</span>
                  <select onChange={(event) => setRole(event.target.value as UserRole)} value={role}>
                    <option value="viewer">Наблюдатель</option>
                    <option value="operator">Инженер</option>
                    <option value="admin">Администратор</option>
                  </select>
                </label>
                <button className="primary-button" disabled={isCreating} type="submit">
                  {isCreating ? "Создаём..." : "Создать пользователя"}
                </button>
              </form>
            </div>
          </article>
        ) : null}
      </section>
    </>
  );
}

function RoleCard({ title, role, text }: { title: string; role: UserRole; text: string }) {
  return (
    <article className="role-card">
      <span>{role}</span>
      <strong>{title}</strong>
      <p>{text}</p>
    </article>
  );
}

function roleLabel(role: UserRole) {
  if (role === "admin") {
    return "Администратор";
  }
  if (role === "operator") {
    return "Инженер";
  }
  return "Наблюдатель";
}
