/**
 * Automated test suite for Night of Glory Bot
 */

const assert = require('node:assert');

// Mock Whacom API send before importing server
const sentMessages = [];
global.fetch = async (url, options) => {
  if (url.includes('/send')) {
    const body = JSON.parse(options.body);
    sentMessages.push(body);
    return {
      json: async () => ({ ok: true, messageId: 'TEST_' + Date.now() })
    };
  }
  return { json: async () => ({}) };
};

const {
  db,
  MAJOR_ZONES,
  handleIncomingMessage
} = require('./server.js');

async function runTests() {
  console.log('--- Starting Night of Glory Bot Verification ---');

  // Clean test tables
  db.exec('DELETE FROM attendees; DELETE FROM prayer_requests; DELETE FROM user_states; DELETE FROM message_logs;');

  // 1. Verify Zones Configuration
  assert.strictEqual(MAJOR_ZONES.length, 10, 'Must have 10 major Port Harcourt zones');
  console.log('✓ 10 Major Port Harcourt Zones loaded properly');

  // 2. Test Welcome Menu on 'hi'
  sentMessages.length = 0;
  await handleIncomingMessage('2348011112222', 'hi', 'Grace');
  assert.ok(sentMessages.length > 0, 'Should reply to greeting');
  assert.ok(sentMessages[0].text.includes('NIGHT OF GLORY'), 'Should include event title in welcome');
  assert.ok(sentMessages[0].text.includes('Pastor David Ogbueli'), 'Should mention host');
  console.log('✓ Greeting & Welcome Menu works');

  // 3. Test Registration Multi-Step Flow
  sentMessages.length = 0;
  // Step 1: Initiate registration
  await handleIncomingMessage('2348011112222', '1', 'Grace');
  assert.ok(sentMessages[0].text.includes('Full Name'), 'Should prompt for full name');

  // Step 2: Provide Name
  sentMessages.length = 0;
  await handleIncomingMessage('2348011112222', 'Grace Wanjiku', 'Grace');
  assert.ok(sentMessages[0].text.includes('Port Harcourt Bus Zone'), 'Should prompt for zone');

  // Step 3: Select Zone 1 (Choba)
  sentMessages.length = 0;
  await handleIncomingMessage('2348011112222', '1', 'Grace');
  assert.ok(sentMessages[0].text.includes('DIGITAL PASS'), 'Should generate Digital Pass');
  assert.ok(sentMessages[0].text.includes('Choba'), 'Should assign Choba zone');
  assert.ok(sentMessages[0].text.includes('NOG-'), 'Should have pass code');

  // Check DB persistence
  const attendee = db.prepare('SELECT * FROM attendees WHERE phone = ?').get('2348011112222');
  assert.ok(attendee, 'Attendee must be saved in database');
  assert.strictEqual(attendee.name, 'Grace Wanjiku');
  assert.ok(attendee.pass_code.startsWith('NOG-'));
  console.log(`✓ Registration flow completed. Issued Pass ID: ${attendee.pass_code}`);

  // 4. Test Zone Inquiry (Natural language)
  sentMessages.length = 0;
  await handleIncomingMessage('2348033334444', 'Where can I board bus at Rumuokoro?', 'John');
  assert.ok(sentMessages[0].text.includes('Rumuokoro Flyover'), 'Should locate Rumuokoro pickup');
  console.log('✓ Natural language Zone inquiry resolved accurately');

  // 5. Test Prayer Request Submission Flow
  sentMessages.length = 0;
  await handleIncomingMessage('2348055556666', '4', 'Emeka');
  assert.ok(sentMessages[0].text.includes('PRAYER REQUEST'), 'Should prompt for prayer');

  sentMessages.length = 0;
  await handleIncomingMessage('2348055556666', 'Praying for healing in my mother spine and job breakthrough in Port Harcourt', 'Emeka');
  assert.ok(sentMessages[0].text.includes('RECEIVED'), 'Should acknowledge prayer');

  const prayer = db.prepare('SELECT * FROM prayer_requests WHERE phone = ?').get('2348055556666');
  assert.ok(prayer, 'Prayer request must be logged in database');
  console.log(`✓ Prayer request logged to pastoral queue: "${prayer.request_text.slice(0, 40)}..."`);

  // 6. Test Venue and Security Inquiries
  sentMessages.length = 0;
  await handleIncomingMessage('2348077778888', 'Is parking safe for my car at the stadium?', 'Amaka');
  assert.ok(sentMessages[0].text.toUpperCase().includes('PARKING'), 'Should provide parking info');
  console.log('✓ Venue & Parking inquiries handled');

  console.log('--- ALL TESTS PASSED SUCCESSFULLY! ---');
  process.exit(0);
}

runTests().catch(err => {
  console.error('Test Failed:', err);
  process.exit(1);
});
