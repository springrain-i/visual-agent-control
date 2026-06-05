// ==================== 业务逻辑 ====================

// 发送邮件
async function doSend() {
  const to = extractEmails(document.getElementById('composeTo').value);
  const cc = extractEmails(document.getElementById('composeCc').value);
  const bcc = extractEmails(document.getElementById('composeBcc').value);
  const subject = document.getElementById('composeSubject').value.trim();
  const body = document.getElementById('composeBody').innerHTML;

  if (to.length === 0) {
    showToast('请填写收件人', 'error');
    return;
  }

  const email = {
    from: 'user@example.com',
    to, cc, bcc,
    subject: subject || '无主题',
    body: body || '',
    sentAt: Date.now(),
    isRead: true,
    isDeleted: false,
    folder: 'sent',
    parentId: null,
    attachments: [...state.attachments]
  };

  const id = await dbAdd(email);
  console.log(`[Email] Sent email #${id} to ${to.join(', ')}`);
  showToast('邮件已发送');
  goInbox();
}

// 保存草稿
async function doSaveDraft() {
  const to = extractEmails(document.getElementById('composeTo').value);
  const cc = extractEmails(document.getElementById('composeCc').value);
  const bcc = extractEmails(document.getElementById('composeBcc').value);
  const subject = document.getElementById('composeSubject').value.trim();
  const body = document.getElementById('composeBody').innerHTML;

  const email = {
    from: 'user@example.com',
    to, cc, bcc,
    subject: subject || '无主题',
    body: body || '',
    sentAt: Date.now(),
    isRead: true,
    isDeleted: false,
    folder: 'draft',
    parentId: null,
    attachments: [...state.attachments]
  };

  const id = await dbAdd(email);
  console.log(`[Email] Saved draft #${id}`);
  showToast('草稿已保存');
  goInbox();
}

// 回复
async function doReply() {
  if (state.selectedIds.size !== 1) return;
  const id = [...state.selectedIds][0];
  doReplyTo(id);
}

async function doReplyTo(id) {
  const email = await dbGet(id);
  if (!email) return;
  showToast('正在回复邮件');
  goCompose({
    to: email.from,
    subject: 'Re: ' + email.subject,
    body: `<br><br>--- 原始邮件 ---<br>${email.body}`,
    isReply: true
  });
}

// 回复全部
async function doReplyAll(id) {
  const email = await dbGet(id || [...state.selectedIds][0]);
  if (!email) return;
  const allRecipients = [email.from, ...(email.to || [])].filter(r => r !== 'user@example.com');
  showToast('正在回复全部');
  goCompose({
    to: allRecipients.join(', '),
    cc: (email.cc || []).join(', '),
    subject: 'Re: ' + email.subject,
    body: `<br><br>--- 原始邮件 ---<br>${email.body}`,
    isReply: true
  });
}

// 转发
async function doForward() {
  if (state.selectedIds.size !== 1) return;
  const id = [...state.selectedIds][0];
  doForwardFromRead(id);
}

async function doForwardFromRead(id) {
  const email = await dbGet(id);
  if (!email) return;
  showToast('正在转发邮件');
  goCompose({
    subject: 'Fwd: ' + email.subject,
    body: `<br><br>--- 转发邮件 ---<br><p><b>发件人:</b> ${email.from}</p><p><b>主题:</b> ${email.subject}</p><br>${email.body}`,
    attachments: email.attachments ? [...email.attachments] : [],
    isForward: true
  });
}

// 删除选中
async function doDeleteSelected() {
  for (const id of state.selectedIds) {
    if (state.currentFolder === 'trash') {
      await deleteEmail(id);
    } else {
      await moveToTrash(id);
    }
  }
  console.log(`[Email] Processed ${state.selectedIds.size} emails`);
  showToast(state.currentFolder === 'trash' ? '已永久删除' : '已移到垃圾桶');
  state.selectedIds.clear();
  updateToolbarState();
  loadEmails();
}

// 标记已读
async function doMarkRead() {
  for (const id of state.selectedIds) {
    const email = await dbGet(id);
    if (email) {
      email.isRead = true;
      await dbUpdate(email);
    }
  }
  console.log(`[Email] Marked ${state.selectedIds.size} as read`);
  showToast('已标记为已读');
  state.selectedIds.clear();
  updateToolbarState();
  loadEmails();
}

// 标记未读
async function doMarkUnread() {
  for (const id of state.selectedIds) {
    const email = await dbGet(id);
    if (email) {
      email.isRead = false;
      await dbUpdate(email);
    }
  }
  console.log(`[Email] Marked ${state.selectedIds.size} as unread`);
  showToast('已标记为未读');
  state.selectedIds.clear();
  updateToolbarState();
  loadEmails();
}

// 移动到文件夹
async function doMoveTo(folder) {
  for (const id of state.selectedIds) {
    await moveEmail(id, folder);
  }
  console.log(`[Email] Moved ${state.selectedIds.size} emails to ${folderNames[folder]}`);
  showToast(`已移动到${folderNames[folder]}`);
  state.selectedIds.clear();
  updateToolbarState();
  loadEmails();
}

// 移动单封邮件
async function moveEmail(id, folder) {
  const email = await dbGet(id);
  if (email) {
    email.folder = folder;
    await dbUpdate(email);
    console.log(`[Email] Moved email #${id} to ${folderNames[folder]}`);
  }
}

// 删除单封邮件（物理删除，仅垃圾桶调用）
async function deleteEmail(id) {
  await dbDelete(id);
  console.log(`[Email] Permanently deleted email #${id}`);
}

// 移动到垃圾桶（软删除）
async function moveToTrash(id) {
  const email = await dbGet(id);
  if (email) {
    email.isDeleted = true;
    email.folder = 'trash';
    await dbUpdate(email);
    console.log(`[Email] Moved email #${id} to trash`);
  }
}

// 种子数据
async function seedDemoEmails() {
  const allEmails = await dbGetAll();
  if (allEmails.length > 0) return;

  const seeds = getSeedEmails();
  for (const email of seeds) {
    await dbAdd(email);
  }
  console.log('[Email] Demo emails seeded');
}

// URL 参数
function handleUrlParams() {
  const params = new URLSearchParams(window.location.search);
  const emailId = params.get('emailId');
  if (emailId) {
    goRead(parseInt(emailId));
  }
}

// 初始化
async function init() {
  await openDB();
  await seedDemoEmails();
  initEventListeners();
  await loadEmails();
  handleUrlParams();
  console.log('[Email] Email client loaded. IndexedDB ready.');
}

init();
