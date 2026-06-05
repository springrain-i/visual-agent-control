// ==================== 事件绑定 ====================
function initEventListeners() {
  // 新建笔记
  document.getElementById('btnNewNote').addEventListener('click', () => goEditor());

  // 返回按钮
  document.getElementById('btnBackFromEditor').addEventListener('click', goDashboard);
  document.getElementById('btnBackFromDetail').addEventListener('click', goDashboard);

  // 保存
  document.getElementById('btnSaveNote').addEventListener('click', saveNote);

  // 删除（编辑器）
  document.getElementById('btnDeleteFromEditor').addEventListener('click', () => {
    if (state.currentNoteId) deleteNote(state.currentNoteId);
    else goDashboard();
  });

  // 删除（详情页）
  document.getElementById('btnDeleteFromDetail').addEventListener('click', () => {
    deleteNote(state.currentNoteId);
  });

  // 编辑（详情页）
  document.getElementById('btnEditNote').addEventListener('click', () => {
    goEditor(state.currentNoteId);
  });

  // 复制链接
  document.getElementById('btnCopyLink').addEventListener('click', copyLink);

  // 标签筛选
  document.querySelectorAll('#tagList .tag-item').forEach(el => {
    el.addEventListener('click', () => {
      document.querySelectorAll('#tagList .tag-item').forEach(t => t.classList.remove('active'));
      el.classList.add('active');
      state.currentTag = el.dataset.tag;
      loadNotes();
    });
  });

  // 搜索（防抖）
  let searchTimer;
  document.getElementById('searchInput').addEventListener('input', (e) => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      state.searchQuery = e.target.value.trim();
      loadNotes();
    }, 300);
  });

  // 加载更多
  document.getElementById('btnLoadMore').addEventListener('click', () => {
    state.page++;
    loadNotes(false);
  });

  // 工具栏按钮
  document.querySelectorAll('#toolbar button').forEach(btn => {
    btn.addEventListener('mousedown', (e) => {
      e.preventDefault(); // 防止失去焦点
      document.execCommand(btn.dataset.cmd, false, null);
      document.getElementById('editorContent').focus();
    });
  });

  // 实时更新工具栏按钮状态
  document.getElementById('editorContent').addEventListener('input', updateToolbarState);
  document.getElementById('editorContent').addEventListener('keyup', updateToolbarState);
  document.getElementById('editorContent').addEventListener('mouseup', updateToolbarState);
  document.getElementById('editorContent').addEventListener('click', updateToolbarState);

  // 标签选择器
  document.querySelectorAll('#tagOptions .tag-option').forEach(el => {
    el.addEventListener('click', () => selectTag(el.dataset.tag));
  });
}

function updateToolbarState() {
  document.querySelectorAll('#toolbar button').forEach(btn => {
    const cmd = btn.dataset.cmd;
    const isActive = document.queryCommandState(cmd);
    btn.classList.toggle('active', isActive);
  });
}
