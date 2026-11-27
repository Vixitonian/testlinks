/**
 * Night of Glory (Port Harcourt) — WhatsApp Assistant & Event Coordinator
 * Powered by Whacom Multi-Session WhatsApp Gateway
 */

const http = require('node:http');
const { DatabaseSync } = require('node:sqlite');
const path = require('node:path');
const fs = require('node:fs');

const PORT = process.env.NOG_PORT || 3700;
const WHACOM_URL = process.env.WHACOM_URL || 'http://127.0.0.1:3500';
const WHACOM_SESSION = process.env.WHACOM_SESSION || 'Vixito';
const WHACOM_API_KEY = process.env.WHACOM_API_KEY || 'wh_d08dd8356d2a929a46aa35bbab4b3b78';

// Database Setup
const DB_FILE = path.join(__dirname, 'nog_event.db');
const db = new DatabaseSync(DB_FILE);

db.exec(`
  CREATE TABLE IF NOT EXISTS attendees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phone TEXT UNIQUE,
    name TEXT,
    zone TEXT,
    pass_code TEXT,
    registered_at INTEGER
  );

  CREATE TABLE IF NOT EXISTS prayer_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phone TEXT,
    name TEXT,
    request_text TEXT,
    created_at INTEGER
  );

  CREATE TABLE IF NOT EXISTS user_states (
    phone TEXT PRIMARY KEY,
    state TEXT,
    temp_data TEXT,
    updated_at INTEGER
  );

  CREATE TABLE IF NOT EXISTS message_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phone TEXT,
    direction TEXT,
    message TEXT,
    created_at INTEGER
  );
`);

// Major Port Harcourt Zones Configuration
const MAJOR_ZONES = [
  {
    id: 1,
    name: 'Choba / Uniport / Alakahia',
    pickup: 'Choba Junction (Opposite Market) & Uniport Abuja Campus Main Gate',
    departure: '4:30 PM & 5:30 PM',
    returnTime: '5:45 AM (Prompt after service)',
    coordinator: 'Brother Emmanuel - 0803 214 5501',
    keywords: ['choba', 'uniport', 'alakahia', 'rumuosi', 'abuja campus']
  },
  {
    id: 2,
    name: 'Rumuokoro / Rukpokwu / Rumuodomaya',
    pickup: 'Rumuokoro Flyover (by Police Post) & Rukpokwu Roundabout',
    departure: '4:30 PM, 5:15 PM & 6:00 PM',
    returnTime: '5:45 AM',
    coordinator: 'Brother David - 0806 432 9910',
    keywords: ['rumuokoro', 'rukpokwu', 'rumuodomaya', 'okoro nu odo', 'airport road junction']
  },
  {
    id: 3,
    name: 'Mile 1 / Mile 3 / Diobu / UST',
    pickup: 'Mile 3 Park (Ikwerre Road) & Isaac Boro Park (Mile 1)',
    departure: '4:30 PM & 5:30 PM',
    returnTime: '5:45 AM',
    coordinator: 'Sister Blessing - 0805 789 1234',
    keywords: ['mile 1', 'mile 3', 'diobu', 'ust', 'rsu', 'isaac boro', 'ikwerre road']
  },
  {
    id: 4,
    name: 'Garrison / Waterlines / Aba Road',
    pickup: 'Garrison Junction (by Aba Road) & Waterlines Bus Stop',
    departure: '4:30 PM & 5:30 PM',
    returnTime: '5:45 AM',
    coordinator: 'Brother Paul - 0812 345 6789',
    keywords: ['garrison', 'waterlines', 'aba road', 'gra', 'artillery']
  },
  {
    id: 5,
    name: 'Woji / Trans-Amadi / Slaughter',
    pickup: 'Woji Estate Junction & Slaughter Roundabout',
    departure: '4:30 PM & 5:30 PM',
    returnTime: '5:45 AM',
    coordinator: 'Brother Daniel - 0809 111 2233',
    keywords: ['woji', 'trans-amadi', 'trans amadi', 'slaughter', 'ykc']
  },
  {
    id: 6,
    name: 'Peter Odili / Abuloma / Amadi-Ama',
    pickup: 'Peter Odili Roundabout (by Total Gospel) & Abuloma Jetty Junction',
    departure: '4:30 PM & 5:30 PM',
    returnTime: '5:45 AM',
    coordinator: 'Sister Joy - 0803 777 8899',
    keywords: ['peter odili', 'abuloma', 'amadi ama', 'amadi-ama', 'somitel']
  },
  {
    id: 7,
    name: 'Oil Mill / Elelenwo / Rumukwurushi',
    pickup: 'Oil Mill Flyover (Market Gate) & Elelenwo Railway Crossing',
    departure: '4:30 PM & 5:30 PM',
    returnTime: '5:45 AM',
    coordinator: 'Brother Samuel - 0814 555 6677',
    keywords: ['oil mill', 'elelenwo', 'rumukwurushi', 'rumuodara', 'tank']
  },
  {
    id: 8,
    name: 'Eleme / Akpajo / Trailer Park',
    pickup: 'Akpajo Junction & Eleme Refinery Gate / Trailer Park',
    departure: '4:15 PM & 5:15 PM',
    returnTime: '5:45 AM',
    coordinator: 'Pastor Jude - 0802 333 4455',
    keywords: ['eleme', 'akpajo', 'trailer park', 'refinery', 'indorama', 'ebubu']
  },
  {
    id: 9,
    name: 'Town / Borokiri / Aggrey Road',
    pickup: 'UTC Junction / Post Office (Aggrey Road) & Borokiri Sandfilled',
    departure: '4:30 PM & 5:15 PM',
    returnTime: '5:45 AM',
    coordinator: 'Brother Michael - 0807 888 9900',
    keywords: ['town', 'borokiri', 'aggrey road', 'utc', 'creek road', 'harsh road']
  },
  {
    id: 10,
    name: 'Igwuruta / Airport Road / Eneka',
    pickup: 'Igwuruta Roundabout & Eneka First Gate',
    departure: '5:00 PM & 6:00 PM',
    returnTime: '5:45 AM',
    coordinator: 'Brother Victor - 0803 999 0011',
    keywords: ['igwuruta', 'eneka', 'airport road', 'alieto', 'stadium axis']
  }
];

// Helper: Send WhatsApp Message via Whacom
async function sendWhatsApp(to, text) {
  try {
    const cleanTo = to.replace(/@.*$/, '').replace(/[^0-9]/g, '');
    const res = await fetch(`${WHACOM_URL}/api/sessions/${WHACOM_SESSION}/send`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': WHACOM_API_KEY
      },
      body: JSON.stringify({
        to: cleanTo,
        text: text
      }),
      signal: AbortSignal.timeout(10000)
    });
    const result = await res.json();
    
    // Log outbound message
    const insertLog = db.prepare('INSERT INTO message_logs (phone, direction, message, created_at) VALUES (?, ?, ?, ?)');
    insertLog.run(cleanTo, 'outbound', text, Date.now());
    
    return result;
  } catch (err) {
    console.error(`[WhatsApp Send Error to ${to}]:`, err.message);
    return { ok: false, error: err.message };
  }
}

// Helper: Generate Random Pass Code
function generatePassCode() {
  return 'NOG-' + Math.floor(10000 + Math.random() * 90000);
}

// Core Event Text Blocks
const WELCOME_MENU = `🌟 *WELCOME TO NIGHT OF GLORY — PORT HARCOURT* 🌟
Host: *Pastor David Ogbueli* (Dominion City Global Mandate)
Guest Evangelists: *Daniel Schott & Andres Bisonni*
Music Ministers: *Chioma Jesus, Minister GUC, Sunmisola Agbebi, Anthony Kani, Rhema Okeleye*

🗓 *Date:* Friday, 4th December 2026
⏰ *Time:* 7:00 PM Till Dawn (Gates Open 4:00 PM)
📍 *Venue:* Main Bowl, Adokiye Amiesimaka Stadium, Along Airport Road, Igwuruta, Port Harcourt.
✨ *Admission & Transportation are 100% FREE!*

Reply with a number to choose an option:
1️⃣ *Register* — Reserve your seat & get Digital Pass
2️⃣ *Free Bus* — Find your Port Harcourt Zone pickup location & time
3️⃣ *Venue & Directions* — Stadium gate info & parking guidelines
4️⃣ *Prayer Request* — Submit your miracle expectation to the ministers
5️⃣ *Ministers Line-up* — About the guest speakers & music ministers
6️⃣ *Live Stream* — Broadcast & audio streaming channels
7️⃣ *Invite Others* — Get a shareable invite message

_Or simply type any question (e.g. "Where can I board bus at Rumuokoro?", "What time does it start?", "Is parking safe?")._`;

const VENUE_INFO = `📍 *VENUE & ACCESS GUIDELINES — ADOKIYE AMIESIMAKA STADIUM*

🏟 *Location:* Main Bowl, Adokiye Amiesimaka Stadium, along Airport Road, Igwuruta, Port Harcourt.
🗺 *Google Maps:* https://maps.app.goo.gl/wY6H9VzR689UuPps5

🚪 *Stadium Gates & Entry:*
• *Gate 1 (VVIP & Ministers):* Reserved for pastoral team, choir, and protocol.
• *Gates 2 & 3 (General Public):* Free entry for all attendees.
• *Gate 4 (Bus Terminus):* Reserved for all dedicated Free Buses arriving from across Port Harcourt.

🚗 *Parking & Security:*
• Free, floodlit, secure parking spaces available inside the stadium grounds.
• Coordinated by Joint Security (Police, FRSC, Rivers State Traffic Task Force & Dominion City Internal Protocol).

⏰ *Gates open at 4:00 PM.* We advise arriving early to secure prime seating close to the main platform!

Reply *1* to Register or *2* to find your Free Bus Pickup.`;

const MINISTERS_INFO = `🙌 *NIGHT OF GLORY 2026 — MINISTERS & GUEST SPEAKERS*

🕊 *Host & General Overseer:*
• *Pastor David Ogbueli* — Senior Pastor, Dominion City Global Mandate. A renowned teacher, apostle, and leadership authority.

🔥 *Guest Evangelists:*
• *Evg. Daniel Schott* (Germany) — Anointed international evangelist witnessing mass healings and salvations worldwide.
• *Evg. Andres Bisonni* (USA/Argentina) — Global healing evangelist carrying the fire of the Holy Spirit.

🎵 *Guest Music Ministers:*
• *Chioma Jesus* — Celebrated African gospel minister of intense high praise.
• *Minister GUC* — Renowned worshipper ('All That Matters', 'Obinigwe').
• *Sunmisola Agbebi* — Powerful prophetic worshipper ('B'Ola', 'My Daddy, My Daddy').
• *Anthony Kani* — Deep worship minister ('Yahweh', 'Same God').
• *Rhema Okeleye* — Dominion City Music Director & gospel psalmist.

Come expecting salvation, extraordinary miracles, physical healings, and life transformation!
Reply *1* to Register or *2* for Free Bus.`;

const STREAM_INFO = `📡 *NIGHT OF GLORY 2026 — LIVE BROADCAST CHANNELS*

If you are joining outside Port Harcourt or connecting family abroad, tune in live on Friday, 4th Dec 2026 from 7:00 PM (WAT):

📻 *Audio Streams:*
• *Dominion City Radio:* http://dominioncity.cc/radio
• *DCAirforce Mobile App:* Available on Google Play & iOS App Store

📺 *Video Broadcasts:*
• *YouTube:* Dominion City Global (https://www.youtube.com/@DominionCityGlobal)
• *Facebook Live:* David Ogbueli & Dominion City Official
• *Mixlr:* https://mixlr.com/dcairforce

Reply *MENU* to return to the main options.`;

const INVITE_TEMPLATE = `📢 *COPY & FORWARD TO YOUR FRIENDS & FAMILY*
━━━━━━━━━━━━━━━━━━━━
🔥 *PORT HARCOURT, IT IS YOUR TIME!* 🔥
*NIGHT OF GLORY 2026* with *Pastor David Ogbueli*

Witness the power of God with international evangelists *Daniel Schott* & *Andres Bisonni*, alongside *Chioma Jesus, Minister GUC, Sunmisola Agbebi, Anthony Kani & Rhema Okeleye*!

📅 *Date:* Friday, 4th December 2026
⏰ *Time:* 7:00 PM Till Dawn
📍 *Venue:* Main Bowl, Adokiye Amiesimaka Stadium, Igwuruta, Port Harcourt.
🚌 *FREE TRANSPORTATION* available across all major zones in Port Harcourt (Choba, Rumuokoro, Mile 3, Garrison, Woji, Peter Odili, Oil Mill, Eleme, Town, Igwuruta)!

✨ *100% Free Admission!*
Reserve your free seat and find your bus pickup point on WhatsApp: https://wa.me/2349016056009?text=Hi
━━━━━━━━━━━━━━━━━━━━`;

// Message Processor & State Handler
async function handleIncomingMessage(phone, incomingText, senderName) {
  const text = (incomingText || '').trim();
  const lower = text.toLowerCase();

  // Log incoming message
  const insertLog = db.prepare('INSERT INTO message_logs (phone, direction, message, created_at) VALUES (?, ?, ?, ?)');
  insertLog.run(phone, 'inbound', text, Date.now());

  // Check ongoing user state
  const stateQuery = db.prepare('SELECT state, temp_data FROM user_states WHERE phone = ?');
  const userState = stateQuery.get(phone);

  // If user says "menu", "reset", "start", clear state and show menu
  if (['menu', 'reset', 'start', 'help', 'hi', 'hello', 'hey', 'good day', 'nog'].includes(lower)) {
    const clearState = db.prepare('DELETE FROM user_states WHERE phone = ?');
    clearState.run(phone);
    await sendWhatsApp(phone, WELCOME_MENU);
    return;
  }

  // Handle active states (Registration or Prayer submission)
  if (userState && userState.state) {
    let tempData = {};
    try { tempData = JSON.parse(userState.temp_data || '{}'); } catch (_) {}

    // STEP 1: Registration - Waiting for Name
    if (userState.state === 'REG_NAME') {
      tempData.name = text;
      const updateState = db.prepare('UPDATE user_states SET state = ?, temp_data = ?, updated_at = ? WHERE phone = ?');
      updateState.run('REG_ZONE', JSON.stringify(tempData), Date.now(), phone);

      let zoneListText = `Great to have you, *${tempData.name}*! 👋\n\nPlease select your *Port Harcourt Bus Zone* for free pick-up:\n\n`;
      MAJOR_ZONES.forEach((z) => {
        zoneListText += `${z.id}️⃣ *${z.name}*\n`;
      });
      zoneListText += `11️⃣ *Other / Driving Personal Car*\n\nReply with the *Zone Number (1 - 11)*:`;
      await sendWhatsApp(phone, zoneListText);
      return;
    }

    // STEP 2: Registration - Waiting for Zone Selection
    if (userState.state === 'REG_ZONE') {
      const zoneNum = parseInt(text.replace(/[^0-9]/g, ''), 10);
      let selectedZone = MAJOR_ZONES.find(z => z.id === zoneNum);
      let zoneName = '';
      let pickupInfo = '';

      if (selectedZone) {
        zoneName = selectedZone.name;
        pickupInfo = `📍 *Bus Pickup Point:* ${selectedZone.pickup}\n⏰ *Departure Time:* ${selectedZone.departure}\n📞 *Coordinator:* ${selectedZone.coordinator}\n`;
      } else {
        // Check if user typed zone name directly
        selectedZone = MAJOR_ZONES.find(z => z.keywords.some(k => lower.includes(k)));
        if (selectedZone) {
          zoneName = selectedZone.name;
          pickupInfo = `📍 *Bus Pickup Point:* ${selectedZone.pickup}\n⏰ *Departure Time:* ${selectedZone.departure}\n📞 *Coordinator:* ${selectedZone.coordinator}\n`;
        } else {
          zoneName = text.length > 0 ? text : 'Personal Transport';
          pickupInfo = `📍 *Access:* Drive directly to Adokiye Amiesimaka Stadium via Airport Road. Free secure parking inside!\n`;
        }
      }

      const passCode = generatePassCode();
      const insertAttendee = db.prepare(`
        INSERT INTO attendees (phone, name, zone, pass_code, registered_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(phone) DO UPDATE SET
          name = excluded.name,
          zone = excluded.zone,
          pass_code = excluded.pass_code,
          registered_at = excluded.registered_at
      `);
      insertAttendee.run(phone, tempData.name || senderName || 'Attendee', zoneName, passCode, Date.now());

      // Clear state
      const clearState = db.prepare('DELETE FROM user_states WHERE phone = ?');
      clearState.run(phone);

      const passConfirmation = `🎉 *CONGRATULATIONS! YOUR SEAT IS RESERVED!* 🎉
━━━━━━━━━━━━━━━━━━━━
🎫 *NIGHT OF GLORY 2026 DIGITAL PASS*
━━━━━━━━━━━━━━━━━━━━
👤 *Attendee:* ${tempData.name || senderName}
🏷 *Pass Code:* *${passCode}*
📍 *Designated Zone:* ${zoneName}

${pickupInfo}
🗓 *Date:* Friday, 4th December 2026
⏰ *Program Time:* 7:00 PM Till Dawn (Gates Open 4:00 PM)
🏟 *Venue:* Main Bowl, Adokiye Amiesimaka Stadium, Igwuruta, PH.
━━━━━━━━━━━━━━━━━━━━
✅ *Instructions:*
1. Save this pass or screenshot it.
2. Arrive at your designated bus pickup by the departure time.
3. Show your pass code for priority bus boarding and stadium entry!

Reply *MENU* to see options or *4* to submit a Prayer Request.`;

      await sendWhatsApp(phone, passConfirmation);
      return;
    }

    // VIEWING_BUS STATE
    if (userState.state === 'VIEWING_BUS') {
      const zoneIndex = parseInt(text.replace(/[^0-9]/g, ''), 10);
      const matchedZone = MAJOR_ZONES.find(z => z.id === zoneIndex) || MAJOR_ZONES.find(z => z.keywords.some(k => lower.includes(k)));
      if (matchedZone) {
        // Clear state
        db.prepare('DELETE FROM user_states WHERE phone = ?').run(phone);
        const zoneDetail = `🚌 *FREE BUS SCHEDULE — ${matchedZone.name.toUpperCase()}*
━━━━━━━━━━━━━━━━━━━━
📍 *Pickup Location:*
${matchedZone.pickup}

⏰ *Departure Time to Stadium:*
${matchedZone.departure} (Prompt!)

🔄 *Return Service:*
${matchedZone.returnTime} (Leaves Stadium back to ${matchedZone.name})

📞 *Zone Bus Coordinator:*
${matchedZone.coordinator}
━━━━━━━━━━━━━━━━━━━━
💡 *Tip:* Free bus services are open to all attendees. Arrive 15 minutes before departure to board comfortably!

Reply *1* to Register or *MENU* for more options.`;
        await sendWhatsApp(phone, zoneDetail);
        return;
      }
    }
    if (userState.state === 'AWAITING_PRAYER') {
      const insertPrayer = db.prepare('INSERT INTO prayer_requests (phone, name, request_text, created_at) VALUES (?, ?, ?, ?)');
      insertPrayer.run(phone, senderName || 'Beloved', text, Date.now());

      const clearState = db.prepare('DELETE FROM user_states WHERE phone = ?');
      clearState.run(phone);

      const prayerReply = `🙏 *PRAYER REQUEST RECEIVED!*

Dear ${senderName || 'Beloved'}, your prayer point has been logged and submitted to the prayer and pastoral team.

_"The prayer of faith shall save the sick, and the Lord shall raise him up." (James 5:15)_

Come with expectation to Adokiye Amiesimaka Stadium on *Friday, 4th December 2026*. Your testimony is guaranteed!

Reply *MENU* to view main options.`;

      await sendWhatsApp(phone, prayerReply);
      return;
    }
  }

  // KEYWORD & MENU MATCHING

  // 1. Registration
  if (lower === '1' || lower.includes('register') || lower.includes('pass') || lower.includes('ticket') || lower.includes('reserve')) {
    // Check if already registered
    const existing = db.prepare('SELECT * FROM attendees WHERE phone = ?').get(phone);
    if (existing && !lower.includes('new') && !lower.includes('change')) {
      const currentPass = `🎫 *YOU ARE ALREADY REGISTERED!*
━━━━━━━━━━━━━━━━━━━━
👤 *Name:* ${existing.name}
🏷 *Pass Code:* *${existing.pass_code}*
📍 *Zone:* ${existing.zone}
🏟 *Venue:* Adokiye Amiesimaka Stadium, Igwuruta, PH.
🗓 *Date:* Friday, 4th December 2026 (7:00 PM till dawn)
━━━━━━━━━━━━━━━━━━━━
Need to update your details? Reply *UPDATE REGISTER*.
Otherwise, reply *2* for Free Bus pickup info.`;
      await sendWhatsApp(phone, currentPass);
      return;
    }

    const saveState = db.prepare(`
      INSERT INTO user_states (phone, state, temp_data, updated_at)
      VALUES (?, ?, ?, ?)
      ON CONFLICT(phone) DO UPDATE SET state = excluded.state, temp_data = excluded.temp_data, updated_at = excluded.updated_at
    `);
    saveState.run(phone, 'REG_NAME', JSON.stringify({}), Date.now());

    await sendWhatsApp(phone, `👋 Welcome to *Night of Glory 2026* Registration!\n\nPlease type your *Full Name* to begin:`);
    return;
  }

  // 2. Free Bus Transport
  if (lower === '2' || lower.includes('bus') || lower.includes('transport') || lower.includes('pickup') || lower.includes('shuttle')) {
    // Check if user specifically requested a zone
    const matchedZone = MAJOR_ZONES.find(z => z.keywords.some(k => lower.includes(k)));
    if (matchedZone) {
      const zoneDetail = `🚌 *FREE BUS SCHEDULE — ${matchedZone.name.toUpperCase()}*
━━━━━━━━━━━━━━━━━━━━
📍 *Pickup Location:*
${matchedZone.pickup}

⏰ *Departure Time to Stadium:*
${matchedZone.departure} (Prompt!)

🔄 *Return Service:*
${matchedZone.returnTime} (Leaves Stadium back to ${matchedZone.name})

📞 *Zone Bus Coordinator:*
${matchedZone.coordinator}
━━━━━━━━━━━━━━━━━━━━
💡 *Tip:* Free bus services are open to all attendees. Arrive 15 minutes before departure to board comfortably!

Reply *1* to Register or *MENU* for more options.`;
      await sendWhatsApp(phone, zoneDetail);
      return;
    }

    // Set state to VIEWING_BUS
    db.prepare(`
      INSERT INTO user_states (phone, state, temp_data, updated_at)
      VALUES (?, ?, ?, ?)
      ON CONFLICT(phone) DO UPDATE SET state = excluded.state, temp_data = excluded.temp_data, updated_at = excluded.updated_at
    `).run(phone, 'VIEWING_BUS', JSON.stringify({}), Date.now());

    // List all zones
    let zonesText = `🚌 *NIGHT OF GLORY 2026 — FREE BUS PICKUP ZONES* 🚌\n_Free pick-up and drop-off from all major parts of Port Harcourt!_\n\n`;
    MAJOR_ZONES.forEach(z => {
      zonesText += `*${z.id}. ${z.name}*\n📍 ${z.pickup}\n⏰ Depart: ${z.departure}\n\n`;
    });
    zonesText += `👉 Reply with your *Zone Number (1 to 10)* or zone name (e.g. *Choba*, *Rumuokoro*, *Woji*) for exact coordinator contacts & guidelines.`;
    await sendWhatsApp(phone, zonesText);
    return;
  }

  // Check explicit zone prefix, e.g. "zone 1", "zone 4" or numbers 8, 9, 10
  const zonePrefixMatch = lower.match(/(?:zone\s*|z\s*)(\d+)/);
  const explicitZoneId = zonePrefixMatch ? parseInt(zonePrefixMatch[1], 10) : (['8', '9', '10'].includes(lower) ? parseInt(lower, 10) : null);
  if (explicitZoneId) {
    const matchedZone = MAJOR_ZONES.find(z => z.id === explicitZoneId);
    if (matchedZone) {
      const zoneDetail = `🚌 *FREE BUS SCHEDULE — ${matchedZone.name.toUpperCase()}*
━━━━━━━━━━━━━━━━━━━━
📍 *Pickup Location:*
${matchedZone.pickup}

⏰ *Departure Time to Stadium:*
${matchedZone.departure} (Prompt!)

🔄 *Return Service:*
${matchedZone.returnTime}

📞 *Zone Bus Coordinator:*
${matchedZone.coordinator}
━━━━━━━━━━━━━━━━━━━━
💡 *Tip:* Boarding is 100% free. No ticket required to board!

Reply *1* to Register for your Digital Pass or *MENU* for options.`;
      await sendWhatsApp(phone, zoneDetail);
      return;
    }
  }

  // 3. Venue & Directions
  if (lower === '3' || lower.includes('venue') || lower.includes('direction') || lower.includes('where') || lower.includes('location') || lower.includes('stadium') || lower.includes('adokiye')) {
    await sendWhatsApp(phone, VENUE_INFO);
    return;
  }

  // 4. Prayer Request
  if (lower === '4' || lower.includes('prayer') || lower.includes('miracle') || lower.includes('expectation') || lower.includes('testimony')) {
    const saveState = db.prepare(`
      INSERT INTO user_states (phone, state, temp_data, updated_at)
      VALUES (?, ?, ?, ?)
      ON CONFLICT(phone) DO UPDATE SET state = excluded.state, temp_data = excluded.temp_data, updated_at = excluded.updated_at
    `);
    saveState.run(phone, 'AWAITING_PRAYER', JSON.stringify({}), Date.now());

    await sendWhatsApp(phone, `✍️ *SUBMIT YOUR PRAYER REQUEST / MIRACLE EXPECTATION*

Please type your prayer point, healing need, or expectation below. Pastor David Ogbueli and the visiting evangelists will stand in faith with you:`);
    return;
  }

  // 5. Ministers
  if (lower === '5' || lower.includes('minister') || lower.includes('speaker') || lower.includes('guest') || lower.includes('pastor') || lower.includes('chioma') || lower.includes('guc') || lower.includes('schott') || lower.includes('bisonni')) {
    await sendWhatsApp(phone, MINISTERS_INFO);
    return;
  }

  // 6. Live Stream
  if (lower === '6' || lower.includes('live') || lower.includes('stream') || lower.includes('radio') || lower.includes('online') || lower.includes('broadcast')) {
    await sendWhatsApp(phone, STREAM_INFO);
    return;
  }

  // 7. Invite Others
  if (lower === '7' || lower.includes('invite') || lower.includes('share') || lower.includes('broadcast')) {
    await sendWhatsApp(phone, INVITE_TEMPLATE);
    return;
  }

  // Natural Language Search across zones
  const naturalZoneMatch = MAJOR_ZONES.find(z => z.keywords.some(k => lower.includes(k)));
  if (naturalZoneMatch) {
    const reply = `🚌 *Free Bus for ${naturalZoneMatch.name}*\n\n📍 *Pickup Location:* ${naturalZoneMatch.pickup}\n⏰ *Departure Time:* ${naturalZoneMatch.departure}\n📞 *Coordinator:* ${naturalZoneMatch.coordinator}\n\nReply *1* to get your Digital Pass or *MENU* for all options.`;
    await sendWhatsApp(phone, reply);
    return;
  }

  // Natural Language General Questions
  if (lower.includes('time') || lower.includes('when') || lower.includes('date') || lower.includes('day')) {
    await sendWhatsApp(phone, `🗓 *Date & Time:* Friday, 4th December 2026 | 7:00 PM till dawn (All-Night Service).\n\nGates open at 4:00 PM at Main Bowl, Adokiye Amiesimaka Stadium, Igwuruta, Port Harcourt.\n\nReply *2* to check your Free Bus pickup point.`);
    return;
  }

  if (lower.includes('cost') || lower.includes('free') || lower.includes('money') || lower.includes('fee') || lower.includes('pay')) {
    await sendWhatsApp(phone, `✨ *100% FREE ADMISSION & FREE TRANSPORT!* ✨\n\nYou do NOT pay for admission or for the buses. All buses across Port Harcourt are provided free of charge.\n\nReply *1* to Register or *2* for Free Bus points.`);
    return;
  }

  if (lower.includes('parking') || lower.includes('car') || lower.includes('drive')) {
    await sendWhatsApp(phone, `🚗 *PARKING AT ADOKIYE AMIESIMAKA STADIUM*\n\nYes! There is ample, secure, floodlit parking inside the stadium grounds with police and security patrols.\n\nIf driving, take Airport Road directly to Igwuruta.\n\nReply *MENU* to view options.`);
    return;
  }

  // Default fallback -> Show welcome menu
  await sendWhatsApp(phone, WELCOME_MENU);
}

// HTTP Server: Webhook & Admin Dashboard
const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);

  // CORS headers
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');

  if (req.method === 'OPTIONS') {
    res.writeHead(204);
    res.end();
    return;
  }

  // 1. Health check
  if (url.pathname === '/health') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ status: 'ok', service: 'night-of-glory-bot', time: new Date().toISOString() }));
    return;
  }

  // 2. Whacom Incoming Webhook
  if (url.pathname === '/webhook' && req.method === 'POST') {
    let body = '';
    req.on('data', chunk => { body += chunk; });
    req.on('end', async () => {
      try {
        const payload = JSON.parse(body || '{}');
        
        // Immediate 200 response to Whacom
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ received: true }));

        // Process message in background
        if (payload.event === 'message' && payload.message) {
          const msg = payload.message;
          // Ignore outgoing messages sent by the bot itself
          if (msg.fromMe) return;

          const phone = payload.jid ? payload.jid.split('@')[0] : '';
          const text = msg.text || '';
          const senderName = msg.sender || 'Friend';

          if (phone && text) {
            await handleIncomingMessage(phone, text, senderName);
          }
        }
      } catch (err) {
        console.error('[Webhook Parse Error]:', err.message);
      }
    });
    return;
  }

  // 3. Admin API: Stats & Attendees List
  if (url.pathname === '/api/stats') {
    try {
      const totalAttendees = db.prepare('SELECT COUNT(*) as count FROM attendees').get().count;
      const totalPrayers = db.prepare('SELECT COUNT(*) as count FROM prayer_requests').get().count;
      const zoneStats = db.prepare('SELECT zone, COUNT(*) as count FROM attendees GROUP BY zone ORDER BY count DESC').all();
      const recentAttendees = db.prepare('SELECT * FROM attendees ORDER BY id DESC LIMIT 20').all();
      const recentPrayers = db.prepare('SELECT * FROM prayer_requests ORDER BY id DESC LIMIT 20').all();

      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({
        ok: true,
        stats: {
          totalAttendees,
          totalPrayers,
          zoneBreakdown: zoneStats
        },
        recentAttendees,
        recentPrayers
      }));
    } catch (err) {
      res.writeHead(500, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ ok: false, error: err.message }));
    }
    return;
  }

  // 4. Admin API: Broadcast message to all registered attendees
  if (url.pathname === '/api/broadcast' && req.method === 'POST') {
    let body = '';
    req.on('data', chunk => { body += chunk; });
    req.on('end', async () => {
      try {
        const { message, zone } = JSON.parse(body || '{}');
        if (!message) {
          res.writeHead(400, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({ error: 'Message is required' }));
          return;
        }

        let query = 'SELECT phone, name FROM attendees';
        let params = [];
        if (zone) {
          query += ' WHERE zone = ?';
          params.push(zone);
        }

        const recipients = db.prepare(query).all(...params);
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ ok: true, recipientCount: recipients.length }));

        // Send messages asynchronously with rate pacing (500ms delay per message)
        (async () => {
          for (const r of recipients) {
            const personalizedMsg = message.replace('{name}', r.name || 'Beloved');
            await sendWhatsApp(r.phone, personalizedMsg);
            await new Promise(res => setTimeout(res, 500));
          }
        })();
      } catch (err) {
        res.writeHead(500, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ ok: false, error: err.message }));
      }
    });
    return;
  }

  // 5. Admin Dashboard HTML
  if (url.pathname === '/' || url.pathname === '/admin') {
    const totalAttendees = db.prepare('SELECT COUNT(*) as count FROM attendees').get().count;
    const totalPrayers = db.prepare('SELECT COUNT(*) as count FROM prayer_requests').get().count;
    const zoneStats = db.prepare('SELECT zone, COUNT(*) as count FROM attendees GROUP BY zone ORDER BY count DESC').all();
    const attendees = db.prepare('SELECT * FROM attendees ORDER BY id DESC LIMIT 50').all();
    const prayers = db.prepare('SELECT * FROM prayer_requests ORDER BY id DESC LIMIT 50').all();

    const html = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Night of Glory (Port Harcourt) — Event Operations Console</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #0b0f19;
      --card-bg: #131b2e;
      --border: #232f48;
      --gold: #f59e0b;
      --gold-light: #fef3c7;
      --cyan: #38bdf8;
      --green: #10b981;
      --text: #f8fafc;
      --muted: #94a3b8;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: 'Plus Jakarta Sans', sans-serif;
      background: var(--bg);
      color: var(--text);
      padding: 32px 24px;
      min-height: 100vh;
    }
    .header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 28px;
      padding-bottom: 20px;
      border-bottom: 1px solid var(--border);
      flex-wrap: wrap;
      gap: 16px;
    }
    .eyebrow {
      font-size: 11px;
      letter-spacing: 2px;
      text-transform: uppercase;
      color: var(--gold);
      font-weight: 700;
      margin-bottom: 6px;
    }
    h1 { font-size: 26px; font-weight: 800; }
    .badge {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 14px;
      border-radius: 9999px;
      background: rgba(16, 185, 129, 0.15);
      border: 1px solid rgba(16, 185, 129, 0.3);
      color: var(--green);
      font-size: 13px;
      font-weight: 600;
    }
    .grid-3 {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 20px;
      margin-bottom: 32px;
    }
    .stat-card {
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 24px;
      box-shadow: 0 4px 20px rgba(0,0,0,0.25);
    }
    .stat-title {
      font-size: 13px;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: 1px;
      font-weight: 600;
      margin-bottom: 10px;
    }
    .stat-val {
      font-size: 38px;
      font-weight: 800;
      color: var(--text);
    }
    .zone-table, .data-table {
      width: 100%;
      border-collapse: collapse;
      margin-top: 14px;
    }
    th, td {
      padding: 12px 14px;
      text-align: left;
      font-size: 13px;
      border-bottom: 1px solid var(--border);
    }
    th {
      background: rgba(255,255,255,0.03);
      color: var(--muted);
      font-weight: 600;
      text-transform: uppercase;
      font-size: 11px;
      letter-spacing: 1px;
    }
    .code {
      font-family: 'JetBrains Mono', monospace;
      color: var(--cyan);
      background: rgba(56, 189, 248, 0.1);
      padding: 2px 6px;
      border-radius: 4px;
      font-size: 12px;
    }
    .section-title {
      font-size: 18px;
      font-weight: 700;
      margin-bottom: 14px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .tabs {
      display: flex;
      gap: 12px;
      margin-bottom: 20px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 10px;
    }
    .tab {
      background: transparent;
      border: none;
      color: var(--muted);
      font-size: 14px;
      font-weight: 600;
      padding: 8px 16px;
      cursor: pointer;
      border-radius: 8px;
    }
    .tab.active {
      color: var(--text);
      background: var(--card-bg);
      border: 1px solid var(--border);
    }
  </style>
</head>
<body>
  <div class="header">
    <div>
      <div class="eyebrow">Dominion City Global Mandate</div>
      <h1>Night of Glory (Port Harcourt) — Operations Console</h1>
      <p style="color: var(--muted); margin-top: 4px; font-size: 14px;">
        Adokiye Amiesimaka Stadium | Friday, 4th Dec 2026 | WhatsApp Assistant: <strong>+2349016056009</strong>
      </p>
    </div>
    <div class="badge">
      <span style="width: 8px; height: 8px; border-radius: 50%; background: var(--green);"></span>
      Assistant Online & Active
    </div>
  </div>

  <div class="grid-3">
    <div class="stat-card">
      <div class="stat-title">Registered Attendees</div>
      <div class="stat-val" style="color: var(--gold);">${totalAttendees}</div>
      <div style="font-size: 12px; color: var(--muted); margin-top: 8px;">Digital passes issued via WhatsApp</div>
    </div>
    <div class="stat-card">
      <div class="stat-title">Prayer Requests Logged</div>
      <div class="stat-val" style="color: var(--cyan);">${totalPrayers}</div>
      <div style="font-size: 12px; color: var(--muted); margin-top: 8px;">Forwarded to pastoral prayer team</div>
    </div>
    <div class="stat-card">
      <div class="stat-title">Major Transit Zones</div>
      <div class="stat-val" style="color: var(--green);">10</div>
      <div style="font-size: 12px; color: var(--muted); margin-top: 8px;">Active Port Harcourt bus routes</div>
    </div>
  </div>

  <div style="display: grid; grid-template-columns: 1fr 2fr; gap: 24px;">
    <div class="stat-card">
      <div class="section-title">🚌 Bus Zone Distribution</div>
      <table class="zone-table">
        <thead>
          <tr>
            <th>Zone</th>
            <th style="text-align: right;">Attendees</th>
          </tr>
        </thead>
        <tbody>
          ${zoneStats.length === 0 ? '<tr><td colspan="2" style="color: var(--muted);">No registrations yet</td></tr>' : ''}
          ${zoneStats.map(z => `
            <tr>
              <td><strong>${z.zone}</strong></td>
              <td style="text-align: right; font-weight: 700; color: var(--gold);">${z.count}</td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>

    <div class="stat-card">
      <div class="section-title">🎫 Recent Registrations</div>
      <table class="data-table">
        <thead>
          <tr>
            <th>Pass ID</th>
            <th>Attendee Name</th>
            <th>Phone</th>
            <th>Zone</th>
            <th>Registered</th>
          </tr>
        </thead>
        <tbody>
          ${attendees.length === 0 ? '<tr><td colspan="5" style="color: var(--muted); text-align: center;">No attendees registered yet</td></tr>' : ''}
          ${attendees.map(a => `
            <tr>
              <td><span class="code">${a.pass_code}</span></td>
              <td><strong>${a.name}</strong></td>
              <td>${a.phone}</td>
              <td>${a.zone}</td>
              <td style="color: var(--muted); font-size: 12px;">${new Date(a.registered_at).toLocaleString()}</td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>
  </div>

  <div class="stat-card" style="margin-top: 24px;">
    <div class="section-title">🙏 Logged Prayer Requests & Expectations</div>
    <table class="data-table">
      <thead>
        <tr>
          <th>Time</th>
          <th>Attendee / Phone</th>
          <th>Miracle Expectation / Prayer Point</th>
        </tr>
      </thead>
      <tbody>
        ${prayers.length === 0 ? '<tr><td colspan="3" style="color: var(--muted); text-align: center;">No prayer requests submitted yet</td></tr>' : ''}
        ${prayers.map(p => `
          <tr>
            <td style="color: var(--muted); font-size: 12px; width: 180px;">${new Date(p.created_at).toLocaleString()}</td>
            <td style="width: 200px;"><strong>${p.name || 'Beloved'}</strong><br><small style="color: var(--muted);">${p.phone}</small></td>
            <td style="line-height: 1.5;">${p.request_text}</td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  </div>
</body>
</html>`;

    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    res.end(html);
    return;
  }

  res.writeHead(404, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({ error: 'Not found' }));
});

// Start Service if run directly
if (require.main === module) {
  server.listen(PORT, '127.0.0.1', () => {
    console.log(`[Night of Glory Bot] Listening on http://127.0.0.1:${PORT}`);
    console.log(`[Night of Glory Bot] Whacom Session: ${WHACOM_SESSION}`);
    console.log(`[Night of Glory Bot] Webhook URL: http://127.0.0.1:${PORT}/webhook`);
  });
}

// Export functions for testing
module.exports = {
  db,
  MAJOR_ZONES,
  handleIncomingMessage,
  sendWhatsApp,
  server
};
