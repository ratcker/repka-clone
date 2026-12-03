import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";

import SiteHeader from "../../components/SiteHeader/SiteHeader.jsx";
import WorkspaceSidebar from "../../components/WorkspaceSidebar/WorkspaceSidebar.jsx";
import Avatar from "../../components/Avatar/Avatar.jsx";
import SessionProposalModal from "../../components/SessionProposalModal/SessionProposalModal.jsx";
import ReviewModal from "../../components/ReviewModal/ReviewModal.jsx";

import { useAuth } from "../../context/AuthContext.jsx";

import { getPublicProfile } from "../../api/client.js";
import {
  acceptInvitation,
  getConversations,
  getInvitations,
  getMessages,
  markConversationAsRead,
  rejectInvitation,
  sendConversationInvitation,
  sendMessage,
} from "../../api/conversationsApi.js";
import { createSessionReview } from "../../api/reviewsApi.js";
import { getSessions, updateSessionStatus } from "../../api/sessionsApi.js";

import "./MessagesPage.css";

const SESSION_STATUS_LABELS = {
  proposed: "Заявка отправлена",
  agreed: "Согласовано",
  in_progress: "Идёт занятие",
  completed: "Завершено",
  under_review: "На проверке",
  cancelled: "Отменено",
  rejected: "Отклонено",
};

const ACTIVE_SESSION_PRIORITY = {
  in_progress: 0,
  agreed: 1,
  proposed: 2,
  completed: 3,
  under_review: 4,
};

const FLOW_STEPS = [
  { key: "proposed", label: "Заявка" },
  { key: "agreed", label: "Согласовано" },
  { key: "in_progress", label: "Идёт урок" },
  { key: "completed", label: "Итог и отзыв" },
];

function getFlowStepIndex(status) {
  if (status === "proposed") return 0;
  if (status === "agreed") return 1;
  if (status === "in_progress") return 2;
  if (status === "completed" || status === "under_review") return 3;
  return -1;
}

function getSessionFlowHint(session, isMentor, otherName) {
  const skill = session.skill?.name || "выбранному навыку";
  if (session.status === "proposed") {
    return isMentor
      ? `${otherName} просит провести занятие по ${skill}. Если время и формат подходят — примите заявку.`
      : `Вы попросили о занятии по ${skill}. Ждём, пока ментор примет заявку.`;
  }
  if (session.status === "agreed") {
    return "Заявка принята! Скиньте ссылку на созвон в чат и нажмите «Начать занятие», когда будете готовы.";
  }
  if (session.status === "in_progress") {
    return "Занятие идёт: общайтесь и обменивайтесь материалами в чате или по ссылке из переписки. По завершении нажмите «Завершить занятие».";
  }
  if (session.status === "completed") {
    if (!isMentor && !session.hasReview) {
      return `Занятие завершено и учтено в практике! Оставьте отзыв ментору по ${skill}.`;
    }
    return `Занятие по ${skill} завершено и засчитано в профиль.`;
  }
  if (session.status === "under_review") {
    return "Завершение занятия оспаривается и находится на проверке администратора.";
  }
  return "";
}


function formatDate(date) {
  if (!date) return "";

  return new Intl.DateTimeFormat("ru-RU", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(date));
}


function getConversationParticipant(conversation, currentUserId) {
  if (!conversation) return {};

  if (conversation.participant) {
    return conversation.participant;
  }

  if (conversation.otherParticipant) {
    return conversation.otherParticipant;
  }

  return (
    conversation.participants?.find(
      (item) => String(item.id) !== String(currentUserId)
    ) || {}
  );
}


function getLastMessagePreview(lastMessage) {
  if (!lastMessage) return "Начните общение";
  if (typeof lastMessage === "string") return lastMessage;
  return lastMessage.text || lastMessage.content || "Начните общение";
}


function MessagesPage() {
  const { conversationId } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const auth = useAuth();
  const user = auth?.user;
  const isAuthenticated = Boolean(auth?.isAuthenticated);

  const recipientId = searchParams.get("userId");

  const [conversations, setConversations] = useState([]);
  const [messages, setMessages] = useState([]);
  const [nextCursor, setNextCursor] = useState(null);
  const [invitations, setInvitations] = useState([]);
  const [outgoingInvitations, setOutgoingInvitations] = useState([]);
  const [invitationProfiles, setInvitationProfiles] = useState({});
  const [recipientProfile, setRecipientProfile] = useState(null);
  const [sessions, setSessions] = useState([]);
  const [actingSessionId, setActingSessionId] = useState(null);
  const [isProposalOpen, setIsProposalOpen] = useState(false);
  const [reviewSession, setReviewSession] = useState(null);
  const [activeTab, setActiveTab] = useState("conversations");

  const [messageText, setMessageText] = useState("");

  const [loading, setLoading] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [sending, setSending] = useState(false);
  const [inviting, setInviting] = useState(false);
  const [actingInvitationId, setActingInvitationId] = useState(null);

  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const messagesEndRef = useRef(null);
  const readConversationIdsRef = useRef(new Set());

  async function handleLogout() {
    try {
      await auth?.logout?.();
    } finally {
      navigate("/about");
    }
  }

  const selectedConversation = conversationId
    ? conversations.find((item) => String(item.id) === String(conversationId)) || null
    : null;

  // Загружаем список диалогов и входящих приглашений
  useEffect(() => {
    if (!isAuthenticated) {
      return;
    }

    let cancelled = false;

    async function loadSidebarData() {
      try {
        const [conversationsData, invitationsData, outgoingData, sessionsData] = await Promise.all([
          getConversations(),
          getInvitations("incoming").catch(() => []),
          getInvitations("outgoing").catch(() => []),
          getSessions().catch(() => []),
        ]);

        if (cancelled) return;

        const pendingIncoming = invitationsData.filter((item) => item.status === "pending");
        const pendingOutgoing = outgoingData.filter((item) => item.status === "pending");

        setConversations(
          conversationsData.map((item) =>
            readConversationIdsRef.current.has(String(item.id))
              ? { ...item, unreadCount: 0 }
              : item
          )
        );
        setInvitations(pendingIncoming);
        setOutgoingInvitations(pendingOutgoing);
        setSessions(Array.isArray(sessionsData) ? sessionsData : []);

        const profileIds = Array.from(
          new Set([
            ...pendingIncoming.map((item) => item.senderId).filter(Boolean),
            ...pendingOutgoing.map((item) => item.recipientId).filter(Boolean),
          ])
        );
        if (profileIds.length > 0) {
          const profiles = await Promise.all(
            profileIds.map((id) => getPublicProfile(id).catch(() => null))
          );
          if (!cancelled) {
            const nextProfiles = {};
            profileIds.forEach((id, index) => {
              if (profiles[index]) {
                nextProfiles[String(id)] = profiles[index];
              }
            });
            setInvitationProfiles(nextProfiles);
          }
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Не удалось загрузить диалоги.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadSidebarData();

    return () => {
      cancelled = true;
    };
  }, [isAuthenticated]);

  useEffect(() => {
    if (!notice) return undefined;
    const timer = window.setTimeout(() => setNotice(""), 3500);
    return () => window.clearTimeout(timer);
  }, [notice]);

  useEffect(() => {
    if (!isAuthenticated || !recipientId || conversationId) {
      return undefined;
    }

    let cancelled = false;
    getPublicProfile(recipientId)
      .then((profile) => {
        if (!cancelled) setRecipientProfile(profile);
      })
      .catch(() => {
        if (!cancelled) setRecipientProfile(null);
      });

    return () => {
      cancelled = true;
    };
  }, [conversationId, isAuthenticated, recipientId]);

  // Загружаем сообщения выбранного диалога
  useEffect(() => {
    if (!isAuthenticated || !conversationId) {
      return;
    }

    let cancelled = false;

    async function loadMessages() {
      setLoadingMessages(true);
      setError("");

      try {
        const data = await getMessages(conversationId, { limit: 50 });

        if (cancelled) return;

        // Бэкенд возвращает от новых к старым; в чате показываем сверху вниз к новым
        setMessages(data.items.slice().reverse());
        setNextCursor(data.page?.nextCursor || null);

        await markConversationAsRead(conversationId);
        readConversationIdsRef.current.add(String(conversationId));

        if (!cancelled) {
          setConversations((previous) =>
            previous.map((item) =>
              String(item.id) === String(conversationId)
                ? { ...item, unreadCount: 0 }
                : item
            )
          );
          messagesEndRef.current?.scrollIntoView({ behavior: "auto" });
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Не удалось загрузить сообщения.");
        }
      } finally {
        if (!cancelled) {
          setLoadingMessages(false);
        }
      }
    }

    loadMessages();

    return () => {
      cancelled = true;
    };
  }, [conversationId, isAuthenticated]);

  // Если перешли по ?userId=... и диалог уже существует, открываем его сразу
  useEffect(() => {
    if (!recipientId || conversationId || conversations.length === 0) {
      return;
    }

    const existing = conversations.find(
      (item) => String(getConversationParticipant(item, user?.id)?.id) === String(recipientId)
    );

    if (existing) {
      navigate(`/messages/${existing.id}`, { replace: true });
    }
  }, [recipientId, conversationId, conversations, user?.id, navigate]);

  // Догружаем более ранние сообщения по курсору
  async function handleLoadOlderMessages() {
    if (!conversationId || !nextCursor || loadingMore) return;

    setLoadingMore(true);
    setError("");

    try {
      const data = await getMessages(conversationId, {
        limit: 50,
        cursor: nextCursor,
      });

      const older = data.items.slice().reverse();
      setMessages((previous) => [...older, ...previous]);
      setNextCursor(data.page?.nextCursor || null);
    } catch (err) {
      setError(err.message || "Не удалось загрузить ранние сообщения.");
    } finally {
      setLoadingMore(false);
    }
  }

  // Отправляем сообщение
  async function handleSendMessage(event) {
    event.preventDefault();

    const text = messageText.trim();

    if (!text || !conversationId || sending) return;

    setSending(true);
    setError("");

    try {
      const created = await sendMessage(conversationId, { text });

      setMessages((previous) => [...previous, created]);
      setConversations((previous) =>
        previous.map((item) =>
          String(item.id) === String(conversationId)
            ? { ...item, lastMessage: created }
            : item
        )
      );
      setMessageText("");

      window.setTimeout(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
      }, 0);
    } catch (err) {
      setError(err.message || "Не удалось отправить сообщение.");
    } finally {
      setSending(false);
    }
  }

  function handleComposerKeyDown(event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      handleSendMessage(event);
    }
  }

  // Отправляем приглашение новому собеседнику
  async function handleInvitation() {
    if (!recipientId || inviting) return;

    setInviting(true);
    setError("");

    try {
      const created = await sendConversationInvitation({ recipientId });
      setOutgoingInvitations((previous) => [
        ...previous,
        created || { id: `pending-${recipientId}`, recipientId, status: "pending" },
      ]);
      setNotice("Приглашение отправлено.");
    } catch (err) {
      setError(err.message || "Не удалось отправить приглашение.");
    } finally {
      setInviting(false);
    }
  }

  async function handleAcceptInvitation(invitationId) {
    if (actingInvitationId) return;

    setActingInvitationId(invitationId);
    setError("");

    try {
      const accepted = await acceptInvitation(invitationId);
      setInvitations((previous) =>
        previous.filter((item) => item.id !== invitationId)
      );

      const refreshedConversations = await getConversations();
      setConversations(refreshedConversations);
      setActiveTab("conversations");
      setNotice("Приглашение принято.");

      if (accepted?.conversationId) {
        navigate(`/messages/${accepted.conversationId}`);
      }
    } catch (err) {
      setError(err.message || "Не удалось принять приглашение.");
    } finally {
      setActingInvitationId(null);
    }
  }

  async function handleRejectInvitation(invitationId) {
    if (actingInvitationId) return;

    setActingInvitationId(invitationId);
    setError("");

    try {
      await rejectInvitation(invitationId);
      setInvitations((previous) =>
        previous.filter((item) => item.id !== invitationId)
      );
      setNotice("Приглашение отклонено.");
    } catch (err) {
      setError(err.message || "Не удалось отклонить приглашение.");
    } finally {
      setActingInvitationId(null);
    }
  }

  async function handleSessionAction(sessionItem, actionName) {
    if (!sessionItem?.id || actingSessionId) return;

    setActingSessionId(sessionItem.id);
    setError("");

    try {
      const updated = await updateSessionStatus(sessionItem.id, actionName);
      setSessions((previous) =>
        previous.map((item) =>
          item.id === sessionItem.id ? { ...item, ...updated } : item
        )
      );
      setNotice(
        `Статус занятия обновлён: ${SESSION_STATUS_LABELS[updated.status] || "готово"}.`
      );
    } catch (err) {
      setError(err.message || "Не удалось обновить статус занятия.");
    } finally {
      setActingSessionId(null);
    }
  }

  async function handleProposalCreated(created) {
    setSessions((previous) => [created, ...previous]);
    setIsProposalOpen(false);
    setNotice("Заявка на занятие отправлена.");

    if (conversationId) {
      try {
        const data = await getMessages(conversationId, { limit: 50 });
        setMessages(data.items.slice().reverse());
        setNextCursor(data.page?.nextCursor || null);
      } catch {
        // Если сообщение не подгрузилось сразу, оно появится при обновлении.
      }
    }
  }

  async function handleSubmitReview(payload) {
    if (!reviewSession) return;

    try {
      await createSessionReview(reviewSession.id, payload);
      setSessions((previous) =>
        previous.map((item) =>
          item.id === reviewSession.id ? { ...item, hasReview: true } : item
        )
      );
      setReviewSession(null);
      setNotice("Спасибо! Отзыв сохранён в профиле ментора.");
    } catch (err) {
      setError(err.message || "Не удалось сохранить отзыв.");
    }
  }

  const currentUserId = user?.id;

  const headerUser = user
    ? {
        displayName: user.displayName || user.email,
        avatarUrl: user.avatarUrl,
      }
    : null;

  const activeMessages = conversationId ? messages : [];
  const otherParticipant = getConversationParticipant(
    selectedConversation,
    currentUserId
  );
  const hasPendingOutgoing = Boolean(
    recipientId &&
      outgoingInvitations.some(
        (item) =>
          String(item.recipientId) === String(recipientId) &&
          item.status === "pending"
      )
  );
  const matchingIncomingInvitation = recipientId
    ? invitations.find(
        (item) =>
          String(item.senderId) === String(recipientId) &&
          item.status === "pending"
      ) || null
    : null;
  const conversationSessions = conversationId
    ? sessions
        .filter((item) => String(item.conversationId) === String(conversationId))
        .slice()
        .sort(
          (a, b) =>
            (ACTIVE_SESSION_PRIORITY[a.status] ?? 99) -
            (ACTIVE_SESSION_PRIORITY[b.status] ?? 99)
        )
    : [];
  const activeSession = conversationSessions[0] || null;
  const hasActiveSession = Boolean(
    activeSession &&
      ["proposed", "agreed", "in_progress"].includes(activeSession.status)
  );
  const isSessionMentor = Boolean(
    activeSession &&
      currentUserId &&
      String(activeSession.mentor?.id) === String(currentUserId)
  );
  const flowStepIndex = activeSession ? getFlowStepIndex(activeSession.status) : -1;
  const totalPendingInvitations = invitations.length + outgoingInvitations.length;
  const totalUnreadCount = conversations.reduce(
    (sum, item) => sum + (Number(item.unreadCount) || 0),
    0
  );
  const activeRecipientProfile =
    recipientId &&
    !conversationId &&
    recipientProfile &&
    String(recipientProfile.userId || recipientProfile.id) === String(recipientId)
      ? recipientProfile
      : null;

  if (!isAuthenticated) {
    return (
      <div className="messages-page">
        <SiteHeader />

        <main className="messages-page__guest">
          <h1>Личные сообщения</h1>

          <p>
            Чтобы пользоваться перепиской,
            необходимо войти в аккаунт.
          </p>

          <Link to="/login">
            Войти
          </Link>
        </main>
      </div>
    );
  }

  return (
    <div className="messages-page">
      <SiteHeader user={headerUser} onLogout={handleLogout} />

      <div className="messages-page__layout">
        <WorkspaceSidebar activeItem="Сообщения" />

        <main className="messages-page__main">
          {/* Список диалогов и приглашений */}
          <aside className="messages-page__sidebar">
            <div className="messages-page__heading">
              <h1>Сообщения</h1>
              {totalUnreadCount > 0 && (
                <span aria-label={`Непрочитанных сообщений: ${totalUnreadCount}`}>
                  {totalUnreadCount}
                </span>
              )}
            </div>

            <div className="messages-page__tabs" role="tablist">
              <button
                type="button"
                role="tab"
                aria-selected={activeTab === "conversations"}
                className={activeTab === "conversations" ? "active" : ""}
                onClick={() => setActiveTab("conversations")}
              >
                Диалоги
              </button>

              <button
                type="button"
                role="tab"
                aria-selected={activeTab === "invitations"}
                className={activeTab === "invitations" ? "active" : ""}
                onClick={() => setActiveTab("invitations")}
              >
                Приглашения
                {totalPendingInvitations > 0 && ` (${totalPendingInvitations})`}
              </button>
            </div>

            {activeTab === "invitations" ? (
              <div className="messages-page__invitation-list">
                <p className="messages-page__invitation-group">Входящие</p>
                {invitations.map((invitation) => {
                  const isBusy = actingInvitationId === invitation.id;
                  const senderProfile = invitationProfiles[String(invitation.senderId)];
                  const senderName =
                    invitation.sender?.displayName ||
                    senderProfile?.displayName ||
                    "Участник платформы";

                  return (
                    <article
                      className="messages-page__invitation"
                      key={invitation.id}
                    >
                      <strong>
                        {invitation.senderId ? (
                          <Link to={`/users/${invitation.senderId}`}>{senderName}</Link>
                        ) : (
                          senderName
                        )}
                      </strong>

                      <p>
                        {invitation.message ||
                          `Приглашает к переписке · ${formatDate(invitation.createdAt)}`}
                      </p>

                      <div>
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => handleAcceptInvitation(invitation.id)}
                        >
                          {isBusy ? "Обработка..." : "Принять"}
                        </button>

                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => handleRejectInvitation(invitation.id)}
                        >
                          Отклонить
                        </button>
                      </div>
                    </article>
                  );
                })}

                {!loading && invitations.length === 0 && (
                  <p className="messages-page__empty">
                    Входящих приглашений нет.
                  </p>
                )}

                {outgoingInvitations.length > 0 && (
                  <>
                    <p className="messages-page__invitation-group">Отправленные вами</p>
                    {outgoingInvitations.map((invitation) => {
                      const recipient = invitationProfiles[String(invitation.recipientId)];
                      const recipientName =
                        recipient?.displayName || "Участник платформы";

                      return (
                        <article
                          className="messages-page__invitation messages-page__invitation--outgoing"
                          key={invitation.id}
                        >
                          <strong>
                            {invitation.recipientId ? (
                              <Link to={`/users/${invitation.recipientId}`}>{recipientName}</Link>
                            ) : (
                              recipientName
                            )}
                          </strong>
                          <p>Отправлено {formatDate(invitation.createdAt)}</p>
                          <span className="messages-page__invitation-status">
                            Ожидает ответа
                          </span>
                        </article>
                      );
                    })}
                  </>
                )}
              </div>
            ) : (
              <div className="messages-page__conversation-list">
                {conversations.map((conversation) => {
                  const participant = getConversationParticipant(
                    conversation,
                    currentUserId
                  );

                  const name =
                    participant.displayName ||
                    conversation.title ||
                    "Собеседник";

                  return (
                    <Link
                      key={conversation.id}
                      to={`/messages/${conversation.id}`}
                      className={`messages-page__conversation ${
                        String(conversationId) === String(conversation.id)
                          ? "active"
                          : ""
                      }`}
                    >
                      <Avatar
                        src={participant.avatarUrl}
                        name={name}
                        size={42}
                      />

                      <div>
                        <strong>{name}</strong>
                        <p>{getLastMessagePreview(conversation.lastMessage)}</p>
                      </div>

                      {conversation.unreadCount > 0 && (
                        <span
                          className="messages-page__unread"
                          aria-label={`Непрочитанных: ${conversation.unreadCount}`}
                        >
                          {conversation.unreadCount}
                        </span>
                      )}
                    </Link>
                  );
                })}

                {loading && (
                  <p className="messages-page__empty">
                    Загрузка диалогов...
                  </p>
                )}

                {!loading && conversations.length === 0 && (
                  <p className="messages-page__empty">
                    У вас пока нет диалогов.
                  </p>
                )}
              </div>
            )}
          </aside>

          {/* Окно переписки */}
          <section className="messages-page__chat">
            {recipientId && !conversationId ? (
              <div className="messages-page__welcome">
                {activeRecipientProfile ? (
                  <div className="messages-page__recipient-card">
                    <Link
                      to={`/users/${encodeURIComponent(recipientId)}`}
                      aria-label={`Профиль: ${activeRecipientProfile.displayName}`}
                    >
                      <Avatar
                        src={activeRecipientProfile.avatarUrl}
                        name={activeRecipientProfile.displayName}
                        size={54}
                      />
                    </Link>
                    <div>
                      <strong>
                        <Link to={`/users/${encodeURIComponent(recipientId)}`}>
                          {activeRecipientProfile.displayName}
                        </Link>
                      </strong>
                      <span>{activeRecipientProfile.location || "Участник Репки"}</span>
                      {activeRecipientProfile.bio && <p>{activeRecipientProfile.bio}</p>}
                    </div>
                  </div>
                ) : (
                  <div className="messages-page__welcome-icon">✉</div>
                )}

                <h2>
                  {matchingIncomingInvitation
                    ? "Вас уже пригласили в переписку"
                    : hasPendingOutgoing
                      ? "Приглашение отправлено"
                      : "Сначала познакомьтесь в переписке"}
                </h2>

                <p>
                  {matchingIncomingInvitation
                    ? "Собеседник уже отправил вам приглашение. Примите его, чтобы открыть чат и договориться о времени занятия."
                    : hasPendingOutgoing
                      ? "Ожидаем, пока собеседник примет приглашение. После этого откроется чат, где можно будет договориться о времени и оформить занятие."
                      : "Отправьте приглашение в личный чат. После согласия собеседника вы сможете обсудить задачу, выбрать удобное время и там же оформить занятие."}
                </p>

                {matchingIncomingInvitation ? (
                  <button
                    type="button"
                    disabled={actingInvitationId === matchingIncomingInvitation.id}
                    onClick={() => handleAcceptInvitation(matchingIncomingInvitation.id)}
                  >
                    {actingInvitationId === matchingIncomingInvitation.id
                      ? "Открываем чат..."
                      : "Принять и открыть чат"}
                  </button>
                ) : (
                  <button
                    type="button"
                    disabled={inviting || hasPendingOutgoing}
                    onClick={handleInvitation}
                  >
                    {inviting
                      ? "Отправка..."
                      : hasPendingOutgoing
                        ? "Ожидает ответа"
                        : "Пригласить в переписку"}
                  </button>
                )}
              </div>
            ) : conversationId ? (
              <>
                <div className="messages-page__chat-header">
                  {otherParticipant?.id ? (
                    <Link
                      to={`/users/${encodeURIComponent(otherParticipant.id)}`}
                      aria-label={`Профиль: ${otherParticipant.displayName || "Собеседник"}`}
                    >
                      <Avatar
                        src={otherParticipant.avatarUrl}
                        name={otherParticipant.displayName || "Собеседник"}
                        size={40}
                      />
                    </Link>
                  ) : (
                    <Avatar
                      src={otherParticipant?.avatarUrl}
                      name={otherParticipant?.displayName || "Собеседник"}
                      size={40}
                    />
                  )}

                  <div>
                    <strong>
                      {otherParticipant?.id ? (
                        <Link to={`/users/${otherParticipant.id}`}>
                          {otherParticipant.displayName || "Личный диалог"}
                        </Link>
                      ) : (
                        otherParticipant?.displayName ||
                        selectedConversation?.title ||
                        "Личный диалог"
                      )}
                    </strong>

                    <span>Личная переписка</span>
                  </div>

                  {otherParticipant?.id && !hasActiveSession && (
                    <button
                      type="button"
                      className="messages-page__propose-session"
                      onClick={() => setIsProposalOpen(true)}
                    >
                      Попросить о занятии
                    </button>
                  )}
                </div>

                {activeSession ? (
                  <div
                    className={`messages-page__session-banner messages-page__session-banner--${activeSession.status}`}
                    role="region"
                    aria-label="Связанное занятие"
                  >
                    <div className="messages-page__session-main">
                      <div className="messages-page__session-info">
                        <span
                          className={`messages-page__session-status messages-page__session-status--${activeSession.status}`}
                        >
                          {SESSION_STATUS_LABELS[activeSession.status] ||
                            activeSession.status}
                        </span>
                        <strong>{activeSession.topic}</strong>
                        <small>
                          {activeSession.skill?.name || "Навык"}
                          {" · "}
                          {isSessionMentor ? "Вы ментор" : "Вы ученик"}
                        </small>
                      </div>

                      <p className="messages-page__session-hint">
                        {getSessionFlowHint(
                          activeSession,
                          isSessionMentor,
                          otherParticipant?.displayName || "Собеседник"
                        )}
                      </p>

                      {flowStepIndex >= 0 && (
                        <ol className="messages-page__flow-steps" aria-label="Этапы занятия">
                          {FLOW_STEPS.map((step, index) => (
                            <li
                              key={step.key}
                              className={
                                index < flowStepIndex
                                  ? "done"
                                  : index === flowStepIndex
                                    ? "current"
                                    : ""
                              }
                            >
                              <span>{index + 1}</span>
                              {step.label}
                            </li>
                          ))}
                        </ol>
                      )}
                    </div>

                    <div className="messages-page__session-actions">
                      {activeSession.status === "proposed" && isSessionMentor && (
                        <>
                          <button
                            type="button"
                            disabled={actingSessionId === activeSession.id}
                            onClick={() => handleSessionAction(activeSession, "accept")}
                          >
                            Принять
                          </button>
                          <button
                            type="button"
                            className="quiet"
                            disabled={actingSessionId === activeSession.id}
                            onClick={() => handleSessionAction(activeSession, "reject")}
                          >
                            Отклонить
                          </button>
                        </>
                      )}
                      {activeSession.status === "proposed" && !isSessionMentor && (
                        <button
                          type="button"
                          className="quiet"
                          disabled={actingSessionId === activeSession.id}
                          onClick={() => handleSessionAction(activeSession, "cancel")}
                        >
                          Отменить заявку
                        </button>
                      )}
                      {activeSession.status === "agreed" && (
                        <>
                          <button
                            type="button"
                            disabled={actingSessionId === activeSession.id}
                            onClick={() => handleSessionAction(activeSession, "start")}
                          >
                            Начать занятие
                          </button>
                          <button
                            type="button"
                            className="quiet"
                            disabled={actingSessionId === activeSession.id}
                            onClick={() => handleSessionAction(activeSession, "cancel")}
                          >
                            Отменить
                          </button>
                        </>
                      )}
                      {activeSession.status === "in_progress" && (
                        <button
                          type="button"
                          disabled={actingSessionId === activeSession.id}
                          onClick={() => handleSessionAction(activeSession, "complete")}
                        >
                          Завершить занятие
                        </button>
                      )}
                      {activeSession.status === "completed" &&
                        !isSessionMentor &&
                        !activeSession.hasReview && (
                          <button
                            type="button"
                            onClick={() => setReviewSession(activeSession)}
                          >
                            Оценить занятие
                          </button>
                        )}
                      {activeSession.status === "completed" && activeSession.hasReview && (
                        <span className="messages-page__session-reviewed">
                          Отзыв оставлен
                        </span>
                      )}
                      <Link className="messages-page__session-link" to="/sessions">
                        К занятиям →
                      </Link>
                    </div>
                  </div>
                ) : (
                  <div className="messages-page__session-guide">
                    <span>
                      Обсудите задачу и удобное время в чате. Когда договоритесь — нажмите{" "}
                      <b>«Попросить о занятии»</b>, чтобы урок засчитался в профиль.
                    </span>
                  </div>
                )}

                <div className="messages-page__message-list">
                  {nextCursor && (
                    <button
                      type="button"
                      className="messages-page__load-more"
                      disabled={loadingMore}
                      onClick={handleLoadOlderMessages}
                    >
                      {loadingMore
                        ? "Загрузка..."
                        : "Загрузить ранние сообщения"}
                    </button>
                  )}

                  {loadingMessages && activeMessages.length === 0 ? (
                    <p className="messages-page__empty">
                      Загружаем сообщения...
                    </p>
                  ) : (
                    activeMessages.map((message) => {
                      const ownMessage =
                        String(message.senderId) === String(currentUserId);

                      return (
                        <div
                          key={message.id}
                          className={`messages-page__message ${
                            ownMessage ? "own" : ""
                          }`}
                        >
                          <div className="messages-page__message-bubble">
                            <p>{message.text || message.content}</p>

                            <time>
                              {formatDate(message.createdAt || message.sentAt)}
                            </time>
                          </div>
                        </div>
                      );
                    })
                  )}

                  {!loadingMessages && activeMessages.length === 0 && (
                    <p className="messages-page__empty">
                      Сообщений пока нет. Начните общение!
                    </p>
                  )}

                  <div ref={messagesEndRef} />
                </div>

                <form
                  className="messages-page__composer"
                  onSubmit={handleSendMessage}
                >
                  <textarea
                    value={messageText}
                    onChange={(event) => setMessageText(event.target.value)}
                    onKeyDown={handleComposerKeyDown}
                    placeholder="Напишите сообщение или отправьте ссылку на учебный материал..."
                    rows={2}
                  />

                  <button
                    type="submit"
                    disabled={sending || !messageText.trim()}
                  >
                    {sending ? "Отправка..." : "Отправить"}
                  </button>
                </form>
              </>
            ) : (
              <div className="messages-page__welcome">
                <div className="messages-page__welcome-icon">✉</div>

                <h2>Ваше пространство для общения</h2>

                <p>
                  Выберите диалог слева или начните
                  переписку с автором публикации.
                </p>
              </div>
            )}
          </section>
        </main>
      </div>

      {isProposalOpen && otherParticipant?.id && (
        <SessionProposalModal
          mentorDisplayName={otherParticipant.displayName}
          mentorId={otherParticipant.id}
          onClose={() => setIsProposalOpen(false)}
          onCreated={handleProposalCreated}
        />
      )}

      {reviewSession && (
        <ReviewModal
          session={reviewSession}
          onClose={() => setReviewSession(null)}
          onSubmit={handleSubmitReview}
        />
      )}

      {(error || notice) && (
        <div className="messages-page__toast" role="status">
          <span>{error || notice}</span>

          <button
            type="button"
            onClick={() => {
              setError("");
              setNotice("");
            }}
          >
            ×
          </button>
        </div>
      )}
    </div>
  );
}

export default MessagesPage;
