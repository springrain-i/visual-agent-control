// ==================== 视图渲染逻辑 ====================

// 切换视图
function showView(viewName) {
  document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
  document.getElementById(viewName + 'View').classList.add('active');
  state.currentView = viewName;
}

// 返回 Dashboard
function goDashboard() {
  showView('dashboard');
  loadNotes();
}

// 进入编辑器（新建或编辑）
function goEditor(noteId = null) {
  state.currentNoteId = noteId;
  showView('editor');

  const titleInput = document.getElementById('editorTitle');
  const contentArea = document.getElementById('editorContent');

  if (noteId) {
    dbGet(noteId).then(note => {
      if (note) {
        titleInput.value = note.title;
        contentArea.innerHTML = note.content;
        selectTag(note.tag);
      }
    });
  } else {
    titleInput.value = '';
    contentArea.innerHTML = '';
    selectTag('personal');
  }
}

// 进入详情页
function goDetail(noteId) {
  state.currentNoteId = noteId;
  showView('detail');

  dbGet(noteId).then(note => {
    if (note) {
      document.getElementById('detailTitle').textContent = note.title || '无标题';
      document.getElementById('detailContent').innerHTML = note.content || '<p style="color:#9ca3af">暂无内容</p>';

      const tagInfo = tagMap[note.tag] || tagMap.personal;
      document.getElementById('detailTag').textContent = tagInfo.label;

      document.getElementById('detailCreated').textContent = formatDate(note.createdAt);
      document.getElementById('detailUpdated').textContent = formatDate(note.updatedAt);
    }
  });
}

// 加载笔记列表
async function loadNotes(reset = true) {
  if (reset) {
    state.page = 1;
  }

  const allNotes = await dbGetAll();

  let filtered = allNotes;
  if (state.currentTag !== 'all') {
    filtered = filtered.filter(n => n.tag === state.currentTag);
  }
  if (state.searchQuery) {
    const q = state.searchQuery.toLowerCase();
    filtered = filtered.filter(n => (n.title || '').toLowerCase().includes(q));
  }

  filtered.sort((a, b) => b.updatedAt - a.updatedAt);

  const end = state.page * state.pageSize;
  const paged = filtered.slice(0, end);

  renderNotes(paged, filtered.length > end);
  updateTagCounts(allNotes);
}

// 渲染笔记列表
function renderNotes(notes, hasMore) {
  const list = document.getElementById('notesList');
  const loadMoreBtn = document.getElementById('btnLoadMore');

  if (notes.length === 0) {
    list.innerHTML = `
      <div class="no-notes">
        <i class="fas fa-file-alt"></i>
        <p>暂无笔记</p>
        <p style="font-size:13px; margin-top:8px">点击「新建笔记」开始创作</p>
      </div>
    `;
    loadMoreBtn.style.display = 'none';
    return;
  }

  list.innerHTML = notes.map(note => {
    const tagInfo = tagMap[note.tag] || tagMap.personal;
    const preview = (note.content || '').replace(/<[^>]*>/g, '').substring(0, 80);
    return `
      <div class="note-card ${tagInfo.class} animate-fadeIn" onclick="goDetail(${note.id})">
        <div class="note-card-header">
          <span class="note-card-title">${escapeHtml(note.title || '无标题')}</span>
          <span class="note-card-time">${formatDate(note.updatedAt)}</span>
        </div>
        <div class="note-card-preview">${escapeHtml(preview) || '暂无内容...'}</div>
        <span class="note-card-tag">${tagInfo.label}</span>
      </div>
    `;
  }).join('');

  loadMoreBtn.style.display = hasMore ? 'inline-block' : 'none';
}

// 更新标签计数
function updateTagCounts(allNotes) {
  document.getElementById('countAll').textContent = allNotes.length;
  document.getElementById('countWork').textContent = allNotes.filter(n => n.tag === 'work').length;
  document.getElementById('countPersonal').textContent = allNotes.filter(n => n.tag === 'personal').length;
  document.getElementById('countInspiration').textContent = allNotes.filter(n => n.tag === 'inspiration').length;
}
