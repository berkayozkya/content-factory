/**
 * Free Serverless Telegram 1-Tap Approval Bridge (Cloudflare Workers — $0/mo, 100k req/day!)
 * (content-factory/deploy/cloudflare_telegram_worker.js)
 *
 * Environment Variables (set in Cloudflare Worker -> Settings -> Variables & Secrets):
 *   TELEGRAM_BOT_TOKEN      : Bot token from @BotFather
 *   TELEGRAM_WEBHOOK_SECRET : Any random password string (verified via X-Telegram-Bot-Api-Secret-Token)
 *   ALLOWED_CHAT_ID         : Your personal Telegram numeric Chat ID (blocks everyone else!)
 *   GITHUB_PAT              : Fine-grained GitHub Token with Contents:Write + Actions:Write on content-factory
 *   GITHUB_REPO             : berkayozkya/content-factory
 */

const CHANNEL_MAP = {
  k1: "kanal_1_fizik",
  k2: "kanal_2_bilgi_soru",
  k3: "kanal_3_ingilizce",
};

export default {
  async fetch(request, env) {
    if (request.method !== "POST") {
      const url = new URL(request.url);
      if (url.pathname === "/tiktok-callback") {
        return Response.redirect("http://localhost:8765/callback" + url.search, 302);
      }
      if (url.pathname === "/terms") {
        return new Response("KineticSim Content Factory Terms of Service: Personal automated publisher.", { status: 200 });
      }
      if (url.pathname === "/privacy") {
        return new Response("KineticSim Content Factory Privacy Policy: Personal use only; no user data shared.", { status: 200 });
      }
      return new Response("Content Factory Approval Bridge OK", { status: 200 });
    }

    // 1) Verify Telegram secret token header
    const hdrSecret = request.headers.get("X-Telegram-Bot-Api-Secret-Token") || "";
    if (env.TELEGRAM_WEBHOOK_SECRET && hdrSecret !== env.TELEGRAM_WEBHOOK_SECRET) {
      return new Response("Unauthorized", { status: 401 });
    }

    const update = await request.json();

    // Support owner text commands inside Telegram: /uret, /fizik, /bilgi, /ingilizce
    if (update.message && update.message.text) {
      const mChatId = String(update.message.chat?.id || "");
      const txt = update.message.text.trim().toLowerCase();
      if (env.ALLOWED_CHAT_ID && mChatId !== String(env.ALLOWED_CHAT_ID)) {
        return new Response("OK", { status: 200 });
      }
      const cmd = txt.split(/\s+/)[0];
      if (cmd === "/rapor") {
        const ghRes = await triggerWorkflow(env, "weekly_report.yml", { days: "7" });
        const msg = ghRes.ok
          ? "📊 3 kanalın canlı YouTube + Instagram büyüme raporu hazırlanıyor (~25 sn içinde buraya düşer)..."
          : `⚠️ Rapor tetiklenemedi (GitHub HTTP ${ghRes.status}): ${(await ghRes.text()).slice(0, 200)}`;
        await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: mChatId, text: msg });
        return new Response("OK", { status: 200 });
      }
      if (cmd === "/yayinla") {
        const ghRes = await triggerDailyFactory(env, "all", true);
        const msg = ghRes.ok
          ? "🚀 3 kanal için anlık otomatik üretim + direkt paylaşım başlatıldı! (~5-8 dk içinde tüm platformlarda yayında.)"
          : `⚠️ Yayın tetiklenemedi (GitHub HTTP ${ghRes.status}): ${(await ghRes.text()).slice(0, 200)}`;
        await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: mChatId, text: msg });
        return new Response("OK", { status: 200 });
      }
      const cmdMap = {
        "/uret": "all",
        "/fizik": "kanal_1_fizik",
        "/bilgi": "kanal_2_bilgi_soru",
        "/ingilizce": "kanal_3_ingilizce",
      };
      const targetCh = cmdMap[cmd];
      if (targetCh) {
        await triggerDailyFactory(env, targetCh);
        await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
          chat_id: mChatId,
          text: `🎬 *${targetCh}* için yeni video üretimi başlatıldı! 3-6 dakika içinde buraya onay butonlarıyla düşecek.`,
          parse_mode: "Markdown",
        });
      }
      return new Response("OK", { status: 200 });
    }

    const cb = update.callback_query;
    if (!cb || !cb.data) {
      return new Response("OK", { status: 200 });
    }

    const chatId = String(cb.message?.chat?.id || "");
    const messageId = cb.message?.message_id;

    // 2) Owner-only guard (nobody else can trigger uploads!)
    if (env.ALLOWED_CHAT_ID && chatId !== String(env.ALLOWED_CHAT_ID)) {
      await tgCall(env.TELEGRAM_BOT_TOKEN, "answerCallbackQuery", {
        callback_query_id: cb.id,
        text: "Bu buton sadece kanal sahibine açıktır.",
        show_alert: true,
      });
      return new Response("OK", { status: 200 });
    }

    const [action, runId, chCode] = cb.data.split("|");
    const brandChannel = CHANNEL_MAP[chCode] || chCode;

    if (action === "r") {
      await tgCall(env.TELEGRAM_BOT_TOKEN, "answerCallbackQuery", {
        callback_query_id: cb.id,
        text: "Reddedildi — video paylaşılmayacak.",
      });
      await tgCall(env.TELEGRAM_BOT_TOKEN, "editMessageReplyMarkup", {
        chat_id: chatId,
        message_id: messageId,
        reply_markup: { inline_keyboard: [[{ text: "❌ REDDEDİLDİ (Paylaşılmadı)", callback_data: "noop" }]] },
      });
      return new Response("OK", { status: 200 });
    }

    if (action === "n" && brandChannel) {
      await tgCall(env.TELEGRAM_BOT_TOKEN, "answerCallbackQuery", {
        callback_query_id: cb.id,
        text: "Yeni video üretimi başlatılıyor!",
      });
      await tgCall(env.TELEGRAM_BOT_TOKEN, "editMessageReplyMarkup", {
        chat_id: chatId,
        message_id: messageId,
        reply_markup: { inline_keyboard: [[{ text: "🔄 YENİ VİDEO ÜRETİLİYOR...", callback_data: "noop" }]] },
      });
      const ghRes = await triggerDailyFactory(env, brandChannel);
      if (!ghRes.ok) {
        const errTxt = await ghRes.text();
        await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
          chat_id: chatId,
          text: `⚠️ Yeni üretim tetiklenemedi (${ghRes.status}): ${errTxt.slice(0, 200)}`,
        });
      }
      return new Response("OK", { status: 200 });
    }

    if (action === "a" && runId && brandChannel) {
      // Immediately acknowledge button tap in Telegram
      await tgCall(env.TELEGRAM_BOT_TOKEN, "answerCallbackQuery", {
        callback_query_id: cb.id,
        text: "Onaylandı! Tüm bağlı platformlarda paylaşılıyor...",
      });
      await tgCall(env.TELEGRAM_BOT_TOKEN, "editMessageReplyMarkup", {
        chat_id: chatId,
        message_id: messageId,
        reply_markup: { inline_keyboard: [[{ text: "⏳ PAYLAŞILIYOR... (30-60 sn)", callback_data: "noop" }]] },
      });

      // Trigger GitHub Actions `publish_approved.yml` via repository_dispatch!
      const ghRes = await fetch(`https://api.github.com/repos/${env.GITHUB_REPO}/dispatches`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${env.GITHUB_PAT}`,
          Accept: "application/vnd.github+json",
          "User-Agent": "ContentFactoryTelegramBridge/1.0",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          event_type: "publish_approved",
          client_payload: {
            run_id: runId,
            brand_channel: brandChannel,
            chat_id: chatId,
            message_id: String(messageId || ""),
          },
        }),
      });

      if (!ghRes.ok) {
        const errTxt = await ghRes.text();
        await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
          chat_id: chatId,
          text: `⚠️ GitHub tetikleme hatası (${ghRes.status}): ${errTxt.slice(0, 200)}`,
        });
      }
    }

    return new Response("OK", { status: 200 });
  },

  async scheduled(event, env, ctx) {
    // Exact-to-the-second Cloudflare Cron Triggers:
    //   - 0 9 * * *    (12:00 TRT) & 30 16 * * * (19:30 TRT) -> Daily 3-channel auto-publish
    //   - 0 18 * * SUN (Sun 21:00 TRT)                       -> Weekly Telegram growth report
    const isWeekly = event.cron === "0 18 * * SUN";
    const ghRes = isWeekly
      ? await triggerWorkflow(env, "weekly_report.yml", { days: "7" })
      : await triggerDailyFactory(env, "all", true);
    console.log(JSON.stringify({ event: "cron_trigger", cron: event.cron, target: isWeekly ? "weekly_report" : "daily_factory", repo: env.GITHUB_REPO, gh_status: ghRes.status }));
    if (!ghRes.ok) {
      const errTxt = await ghRes.text();
      console.error(JSON.stringify({ event: "cron_error", cron: event.cron, gh_status: ghRes.status, err: errTxt.slice(0, 300) }));
      if (env.TELEGRAM_BOT_TOKEN && env.ALLOWED_CHAT_ID) {
        await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
          chat_id: String(env.ALLOWED_CHAT_ID),
          text: `⚠️ Otomatik görev tetiklenemedi (Cloudflare Cron ${event.cron} -> GitHub HTTP ${ghRes.status}): ${errTxt.slice(0, 220)}`,
        });
      }
      throw new Error(`GitHub dispatch failed: HTTP ${ghRes.status} ${errTxt.slice(0, 200)}`);
    }
  },
};

async function triggerWorkflow(env, workflowFile, inputs) {
  return fetch(`https://api.github.com/repos/${env.GITHUB_REPO}/actions/workflows/${workflowFile}/dispatches`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_PAT}`,
      Accept: "application/vnd.github+json",
      "User-Agent": "ContentFactoryTelegramBridge/1.0",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      ref: "main",
      inputs: inputs,
    }),
  });
}

async function triggerDailyFactory(env, channel, runPublish = false) {
  return triggerWorkflow(env, "daily_factory.yml", {
    channel: channel,
    both_kanal2: "false",
    run_publish: runPublish ? "true" : "false",
  });
}

async function tgCall(token, method, body) {
  return fetch(`https://api.telegram.org/bot${token}/${method}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}
