# Night of Glory (Port Harcourt) — WhatsApp Assistant & Transit Coordinator

Dedicated WhatsApp Assistant service for the **Night of Glory** mega crusade at **Main Bowl, Adokiye Amiesimaka Stadium, Igwuruta, Port Harcourt**, hosted by **Pastor David Ogbueli (Dominion City Global Mandate)** with guest evangelists **Daniel Schott** and **Andres Bisonni**.

Powered by the **Whacom Multi-Session WhatsApp Gateway** (`whacom.dxinnovationhub.com`).

---

## 🌟 Event Details
* **Host:** Pastor David Ogbueli (Dominion City)
* **Guest Evangelists:** Evg. Daniel Schott & Evg. Andres Bisonni
* **Music Ministers:** Chioma Jesus, Minister GUC, Sunmisola Agbebi, Anthony Kani, Rhema Okeleye
* **Date:** Friday, 4th December 2026
* **Time:** 7:00 PM till dawn (Gates open 4:00 PM)
* **Venue:** Main Bowl, Adokiye Amiesimaka Stadium, along Airport Road, Igwuruta, Port Harcourt, Rivers State.
* **Admission:** 100% Free
* **Transportation:** 100% Free Bus shuttles across all major zones in Port Harcourt

---

## 🚌 10 Major Port Harcourt Free Transit Zones
1. **Choba / Uniport / Alakahia:** Choba Junction & Uniport Abuja Campus Gate
2. **Rumuokoro / Rukpokwu / Rumuodomaya:** Rumuokoro Flyover (Police Post) & Rukpokwu Roundabout
3. **Mile 1 & 3 / Diobu / UST:** Mile 3 Park (Ikwerre Rd) & Isaac Boro Park
4. **Garrison / Waterlines / Aba Road:** Garrison Junction & Waterlines Bus Stop
5. **Woji / Trans-Amadi / Slaughter:** Woji Estate Junction & Slaughter Roundabout
6. **Peter Odili / Abuloma / Amadi-Ama:** Peter Odili Roundabout & Abuloma Jetty Junction
7. **Oil Mill / Elelenwo / Rumukwurushi:** Oil Mill Market Gate & Elelenwo Railway Crossing
8. **Eleme / Akpajo / Trailer Park:** Akpajo Junction & Eleme Refinery Gate / Trailer Park
9. **Town / Borokiri / Aggrey Road:** UTC Junction / Post Office & Borokiri Sandfilled
10. **Igwuruta / Airport Road / Eneka:** Igwuruta Roundabout & Eneka First Gate

---

## 🤖 Assistant Menu & Conversational Flows

| Command / Trigger | Action |
| :--- | :--- |
| `1` / `Register` | Interactive 2-step registration: captures attendee name & Port Harcourt zone, assigns nearest pickup point, and issues a Digital Pass (`NOG-XXXXX`). |
| `2` / `Free Bus` | Lists all 10 Port Harcourt transit zones with pickup locations, departure schedules, and bus coordinator hotlines. |
| `3` / `Venue` | Stadium gate instructions (Gates 1, 2, 3, 4), parking guidelines, and Google Maps directions. |
| `4` / `Prayer Request` | Logs attendee miracle expectations and healing needs directly into the pastoral prayer queue. |
| `5` / `Ministers` | Background on Pastor David Ogbueli, Daniel Schott, Andres Bisonni, Chioma Jesus, GUC, and Sunmisola Agbebi. |
| `6` / `Live Stream` | DCAirforce mobile app, Dominion City Radio, and YouTube / Mixlr live stream links. |
| `7` / `Invite Others` | Ready-to-forward WhatsApp promotional copy for attendees to broadcast to family and church groups. |
| *Natural Language* | Smart keyword and zone detection for free-form questions (e.g. *"Where can I board bus at Rumuokoro?"*, *"What time does it start?"*, *"Is parking secure?"*). |

---

## 🛠 Tech Stack & Architecture
* **Gateway:** Whacom Multi-Session WhatsApp Gateway (`http://127.0.0.1:3500` / `https://whacom.dxinnovationhub.com`)
* **Session ID:** `Vixito` (`wh_d08dd8356d2a929a46aa35bbab4b3b78`)
* **Runtime:** Node.js v24 (Native `node:sqlite` and `node:http`)
* **Database:** SQLite (`nog_event.db`) with tables: `attendees`, `prayer_requests`, `user_states`, `message_logs`
* **Local Port:** `3700` (`http://127.0.0.1:3700`)
* **Webhook Endpoint:** `http://127.0.0.1:3700/webhook`

---

## 📊 Endpoints & Operations Console
* `GET /health` — Service health check
* `POST /webhook` — Whacom incoming WhatsApp event receiver
* `GET /` or `GET /admin` — Operations Console with real-time attendee statistics, zone distribution, and prayer requests
* `GET /api/stats` — JSON statistics endpoint
* `POST /api/broadcast` — Broadcast announcements/reminders to registered attendees (by zone or all)
