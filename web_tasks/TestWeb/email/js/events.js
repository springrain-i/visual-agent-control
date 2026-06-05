// ==================== 事件绑定 ====================
function initEventListeners() {
  // 写邮件
  document.getElementById('btnCompose').addEventListener('click', () => goCompose());

  // 返回
  document.getElementById('btnBackFromCompose').addEventListener('click', goInbox);
  document.getElementById('btnBackFromRead').addEventListener('click', goInbox);

  // 工具栏操作
  document.getElementById('btnReply').addEventListener('click', () => doReply());
  document.getElementById('btnForward').addEventListener('click', () => doForward());
  document.getElementById('btnDelete').addEventListener('click', () => doDeleteSelected());
  document.getElementById('btnMarkRead').addEventListener('click', () => doMarkRead());
  document.getElementById('btnMarkUnread').addEventListener('click', () => doMarkUnread());

  // 移动到下拉
  document.getElementById('btnMoveTo').addEventListener('click', (e) => {
    e.stopPropagation();
    const menu = document.getElementById('moveMenu');
    const rect = e.currentTarget.getBoundingClientRect();
    menu.style.top = (rect.bottom + 4) + 'px';
    menu.style.left = rect.left + 'px';
    menu.classList.toggle('show');
  });
  document.querySelectorAll('#moveMenu .dropdown-item').forEach(item => {
    item.addEventListener('click', () => {
      doMoveTo(item.dataset.folder);
      document.getElementById('moveMenu').classList.remove('show');
    });
  });

  // 搜索
  let searchTimer;
  document.getElementById('searchInput').addEventListener('input', (e) => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.searchQuery = e.target.value.trim();
      loadEmails();
    }, 300);
  });

  // 文件夹切换
  document.querySelectorAll('#folderList .folder-item').forEach(item => {
    item.addEventListener('click', () => {
      document.querySelectorAll('#folderList .folder-item').forEach(f => f.classList.remove('active'));
      item.classList.add('active');
      state.currentFolder = item.dataset.folder;
      state.selectedIds.clear();
      updateToolbarState();
      loadEmails();
    });
  });

  // 全选
  document.getElementById('selectAllCheckbox').addEventListener('change', (e) => {
    const allEmails = document.querySelectorAll('.email-item');
    allEmails.forEach(el => {
      const id = parseInt(el.dataset.id);
      const cb = el.querySelector('input[type="checkbox"]');
      if (e.target.checked) {
        state.selectedIds.add(id);
        el.classList.add('selected');
        cb.checked = true;
      } else {
        state.selectedIds.delete(id);
        el.classList.remove('selected');
        cb.checked = false;
      }
    });
    updateToolbarState();
  });

  // 排序
  document.querySelectorAll('.sort-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.sort-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      state.sortBy = btn.dataset.sort;
      loadEmails();
    });
  });

  // 发送
  document.getElementById('btnSend').addEventListener('click', doSend);

  // 存草稿
  document.getElementById('btnSaveDraft').addEventListener('click', doSaveDraft);

  // 取消
  document.getElementById('btnCancelCompose').addEventListener('click', goInbox);

  // 抄送折叠
  document.getElementById('ccToggle').addEventListener('click', () => {
    const cc = document.getElementById('ccContent');
    cc.style.display = cc.style.display === 'none' ? 'block' : 'none';
  });

  // 附件上传
  document.getElementById('attachInput').addEventListener('change', (e) => {
    const files = Array.from(e.target.files);
    files.forEach(f => {
      state.attachments.push({ name: f.name, size: f.size });
    });
    renderAttachments();
    e.target.value = '';
  });

  // 富文本工具栏
  document.querySelectorAll('#composeToolbar button').forEach(btn => {
    btn.addEventListener('click', () => {
      document.execCommand(btn.dataset.cmd, false, null);
      document.getElementById('composeBody').focus();
    });
  });

  // 阅读页操作
  document.getElementById('btnReplyFromRead').addEventListener('click', () => doReplyTo(state.currentEmailId));
  document.getElementById('btnReplyAllFromRead').addEventListener('click', () => doReplyAll(state.currentEmailId));
  document.getElementById('btnForwardFromRead').addEventListener('click', () => doForwardFromRead(state.currentEmailId));
  document.getElementById('btnDeleteFromRead').addEventListener('click', async () => {
    if (state.currentFolder === 'trash') {
      await deleteEmail(state.currentEmailId);
      showToast('已永久删除', 'error');
    } else {
      await moveToTrash(state.currentEmailId);
      showToast('已移到垃圾桶');
    }
    goInbox();
  });

  // 标记下拉
  document.getElementById('btnMarkFromRead').addEventListener('click', (e) => {
    e.stopPropagation();
    const menu = document.getElementById('markMenu');
    const rect = e.currentTarget.getBoundingClientRect();
    menu.style.bottom = (window.innerHeight - rect.top + 4) + 'px';
    menu.style.left = rect.left + 'px';
    menu.style.top = 'auto';
    menu.classList.toggle('show');
  });
  document.querySelectorAll('#markMenu .dropdown-item').forEach(item => {
    item.addEventListener('click', async () => {
      await moveEmail(state.currentEmailId, item.dataset.folder);
      showToast(`已移动到${folderNames[item.dataset.folder]}`);
      document.getElementById('markMenu').classList.remove('show');
      goInbox();
    });
  });

  // 上下导航
  document.getElementById('btnPrevEmail').addEventListener('click', () => {
    if (state.navIndex > 0) goRead(state.navList[state.navIndex - 1]);
  });
  document.getElementById('btnNextEmail').addEventListener('click', () => {
    if (state.navIndex < state.navList.length - 1) goRead(state.navList[state.navIndex + 1]);
  });

  // 点击其他地方关闭下拉菜单
  document.addEventListener('click', () => {
    document.querySelectorAll('.dropdown-menu').forEach(m => m.classList.remove('show'));
  });
}

// 渲染附件列表
function renderAttachments() {
  const list = document.getElementById('attachmentList');
  list.innerHTML = state.attachments.map((a, i) => `
    <div class="attachment-chip">
      <i class="fas fa-paperclip"></i>
      <span>${escapeHtml(a.name)}</span>
      <span class="remove-attach" onclick="removeAttachment(${i})"><i class="fas fa-times"></i></span>
    </div>
  `).join('');
}

function removeAttachment(index) {
  state.attachments.splice(index, 1);
  renderAttachments();
}

// 切换选中邮件
function toggleSelectEmail(id) {
  if (state.selectedIds.has(id)) {
    state.selectedIds.delete(id);
  } else {
    state.selectedIds.add(id);
  }
  const el = document.querySelector(`.email-item[data-id="${id}"]`);
  if (el) {
    el.classList.toggle('selected');
    const cb = el.querySelector('input[type="checkbox"]');
    if (cb) cb.checked = state.selectedIds.has(id);
  }
  updateToolbarState();
}
