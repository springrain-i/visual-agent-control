// ==================== 视图渲染逻辑 ====================

// 切换视图
function showView(viewName) {
  document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
  document.getElementById(viewName + 'View').classList.add('active');
  state.currentView = viewName;
}

// 返回收件箱
function goInbox() {
  showView('inbox');
  state.selectedIds.clear();
  updateToolbarState();
  loadEmails();
}

// 进入写邮件页面
function goCompose(prefill = {}) {
  showView('compose');
  document.getElementById('composeTo').value = prefill.to || '';
  document.getElementById('composeCc').value = prefill.cc || '';
  document.getElementById('composeBcc').value = prefill.bcc || '';
  document.getElementById('composeSubject').value = prefill.subject || '';
  document.getElementById('composeBody').innerHTML = prefill.body || '';
  document.getElementById('composeTitle').textContent = prefill.isDraft ? '编辑草稿' : (prefill.isForward ? '转发邮件' : (prefill.isReply ? '回复邮件' : '写邮件'));

  state.attachments = prefill.attachments ? [...prefill.attachments] : [];
  renderAttachments();

  // 重置抄送区
  document.getElementById('ccContent').style.display = 'none';
}

// 进入阅读邮件页面
function goRead(emailId) {
  state.currentEmailId = emailId;
  showView('read');

  dbGet(emailId).then(email => {
    if (!email) return;

    // 标记已读
    if (!email.isRead) {
      email.isRead = true;
      dbUpdate(email);
      updateFolderBadges();
      showToast('已标记为已读');
    }

    document.getElementById('readSubject').textContent = email.subject || '无主题';
    document.getElementById('readFrom').textContent = email.from || '-';
    document.getElementById('readTo').textContent = formatEmailList(email.to);
    document.getElementById('readTime').textContent = formatFullDate(email.sentAt);

    // 抄送
    const ccRow = document.getElementById('readCcRow');
    if (email.cc && email.cc.length > 0) {
      ccRow.style.display = 'flex';
      document.getElementById('readCc').textContent = formatEmailList(email.cc);
    } else {
      ccRow.style.display = 'none';
    }

    // 附件
    const attachSection = document.getElementById('attachmentsSection');
    const attachList = document.getElementById('attachmentsList');
    if (email.attachments && email.attachments.length > 0) {
      attachSection.style.display = 'block';
      attachList.innerHTML = email.attachments.map(a => `
        <div class="attach-item">
          <i class="fas fa-file"></i>
          <span>${escapeHtml(a.name)}</span>
          <span class="attach-size">(${formatFileSize(a.size)})</span>
        </div>
      `).join('');
    } else {
      attachSection.style.display = 'none';
    }

    // 正文
    document.getElementById('readContent').innerHTML = email.body || '<p style="color:#9ca3af">无正文内容</p>';

    // 更新上下导航按钮
    updateNavArrows(emailId);
  });
}

// 加载邮件列表
async function loadEmails(reset = true) {
  if (reset) state.page = 1;

  const allEmails = await dbGetAll();

  // 过滤当前文件夹
  let filtered = allEmails.filter(e => e.folder === state.currentFolder);
  // 非垃圾桶不显示已删除标记的邮件
  if (state.currentFolder !== 'trash') {
    filtered = filtered.filter(e => !e.isDeleted);
  }

  // 搜索
  if (state.searchQuery) {
    const q = state.searchQuery.toLowerCase();
    filtered = filtered.filter(e =>
      (e.from || '').toLowerCase().includes(q) ||
      (e.subject || '').toLowerCase().includes(q) ||
      (e.body || '').replace(/<[^>]*>/g, '').toLowerCase().includes(q)
    );
  }

  // 排序
  if (state.sortBy === 'time') {
    filtered.sort((a, b) => b.sentAt - a.sentAt);
  } else {
    filtered.sort((a, b) => (a.from || '').localeCompare(b.from || ''));
  }

  // 分页
  const start = 0;
  const end = state.page * state.pageSize;
  const paged = filtered.slice(start, end);
  const totalPages = Math.ceil(filtered.length / state.pageSize) || 1;

  renderEmailList(paged);
  renderPagination(state.page, totalPages);
  updateFolderBadges();
}

// 渲染邮件列表
function renderEmailList(emails) {
  const list = document.getElementById('emailList');

  if (emails.length === 0) {
    list.innerHTML = `<div class="no-emails"><i class="fas fa-inbox"></i><p>暂无邮件</p></div>`;
    return;
  }

  list.innerHTML = emails.map(email => {
    const isSelected = state.selectedIds.has(email.id);
    const preview = (email.body || '').replace(/<[^>]*>/g, '').substring(0, 60);
    const hasAttach = email.attachments && email.attachments.length > 0;
    return `
      <div class="email-item ${email.isRead ? '' : 'unread'} ${isSelected ? 'selected' : ''}" data-id="${email.id}" onclick="goRead(${email.id}); event.stopPropagation();">
        <input type="checkbox" ${isSelected ? 'checked' : ''} onclick="event.stopPropagation(); toggleSelectEmail(${email.id})">
        <span class="email-sender">${escapeHtml(email.from || '未知')}</span>
        <span class="email-subject-text">${escapeHtml(email.subject || '无主题')}</span>
        <span class="email-preview">${escapeHtml(preview)}</span>
        ${hasAttach ? '<span class="email-attach"><i class="fas fa-paperclip"></i></span>' : ''}
        <span class="email-time">${formatDate(email.sentAt)}</span>
      </div>
    `;
  }).join('');
}

// 渲染分页
function renderPagination(current, total) {
  const container = document.getElementById('pagination');
  if (total <= 1) { container.innerHTML = ''; return; }

  let html = `<button class="page-btn" ${current <= 1 ? 'disabled' : ''} onclick="goPage(${current - 1})">上一页</button>`;
  for (let i = 1; i <= total; i++) {
    if (i === 1 || i === total || Math.abs(i - current) <= 1) {
      html += `<button class="page-btn ${i === current ? 'active' : ''}" onclick="goPage(${i})">${i}</button>`;
    } else if (i === current - 2 || i === current + 2) {
      html += `<span class="page-info">...</span>`;
    }
  }
  html += `<button class="page-btn" ${current >= total ? 'disabled' : ''} onclick="goPage(${current + 1})">下一页</button>`;
  html += `<span class="page-info">共 ${total} 页</span>`;
  container.innerHTML = html;
}

function goPage(page) {
  state.page = page;
  loadEmails(false);
}

// 更新工具栏状态
function updateToolbarState() {
  const hasSelection = state.selectedIds.size > 0;
  document.getElementById('btnReply').disabled = !hasSelection;
  document.getElementById('btnForward').disabled = !hasSelection;
  document.getElementById('btnDelete').disabled = !hasSelection;
  document.getElementById('btnMarkRead').disabled = !hasSelection;
  document.getElementById('btnMarkUnread').disabled = !hasSelection;
  document.getElementById('btnMoveTo').disabled = !hasSelection;
}

// 更新文件夹徽章
async function updateFolderBadges() {
  const allEmails = await dbGetAll();
  const folders = ['inbox', 'sent', 'draft', 'spam', 'trash'];
  folders.forEach(f => {
    const count = allEmails.filter(e => e.folder === f && !e.isDeleted && !e.isRead).length;
    const badge = document.getElementById('badge' + f.charAt(0).toUpperCase() + f.slice(1));
    if (badge) badge.textContent = count;
  });
}

// 更新上下导航
function updateNavArrows(currentId) {
  const allEmails = [];
  dbGetAll().then(emails => {
    const filtered = emails.filter(e => e.folder === state.currentFolder && !e.isDeleted);
    filtered.sort((a, b) => b.sentAt - a.sentAt);
    const idx = filtered.findIndex(e => e.id === currentId);

    document.getElementById('btnPrevEmail').disabled = idx <= 0;
    document.getElementById('btnNextEmail').disabled = idx >= filtered.length - 1;

    // 存储导航数据
    state.navList = filtered.map(e => e.id);
    state.navIndex = idx;
  });
}
