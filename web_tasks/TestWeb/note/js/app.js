// ==================== 入口初始化 + 业务逻辑 ====================

// 保存笔记
async function saveNote() {
  const title = document.getElementById('editorTitle').value.trim() || '无标题';
  const content = document.getElementById('editorContent').innerHTML;
  const tag = state.selectedTag;
  const now = Date.now();

  if (state.currentNoteId) {
    const note = await dbGet(state.currentNoteId);
    if (note) {
      note.title = title;
      note.content = content;
      note.tag = tag;
      note.updatedAt = now;
      await dbUpdate(note);
      console.log(`[Note] Updated note #${note.id}`);
      showToast('笔记已更新');
    }
  } else {
    const note = {
      title,
      content,
      tag,
      createdAt: now,
      updatedAt: now
    };
    const id = await dbAdd(note);
    state.currentNoteId = id;
    console.log(`[Note] Created note #${id}`);
    showToast('笔记已创建');
  }

  goDashboard();
}

// 删除笔记
async function deleteNote(id) {
  if (!confirm('确定要删除这条笔记吗？此操作不可撤销。')) return;

  await dbDelete(id);
  console.log(`[Note] Deleted note #${id}`);
  showToast('笔记已删除', 'error');
  goDashboard();
}

// 复制链接
function copyLink() {
  const url = `${window.location.origin}${window.location.pathname}?noteId=${state.currentNoteId}`;
  navigator.clipboard.writeText(url).then(() => {
    const btn = document.getElementById('btnCopyLink');
    btn.classList.add('copied');
    btn.innerHTML = '<i class="fas fa-check"></i> 已复制';
    showToast('链接已复制到剪贴板');
    setTimeout(() => {
      btn.classList.remove('copied');
      btn.innerHTML = '<i class="fas fa-link"></i> 复制链接';
    }, 2000);
  });
}

// 种子数据
async function seedDemoNotes() {
  const allNotes = await dbGetAll();
  if (allNotes.length > 0) return;

  const demoNotes = [
    {
      title: '欢迎使用网页笔记',
      content: '<p>这是一个基于 <b>IndexedDB</b> 的本地笔记应用。</p><ul><li>支持富文本编辑</li><li>支持标签分类</li><li>支持搜索和筛选</li></ul><p>开始创建你的第一条笔记吧！</p>',
      tag: 'personal',
      createdAt: Date.now() - 86400000,
      updatedAt: Date.now() - 86400000
    },
    {
      title: '项目会议记录',
      content: '<p><b>日期</b>: 2026-06-03</p><p><b>参会人员</b>: 张三、李四、王五</p><ol><li>讨论新需求</li><li>确定技术选型</li><li>分配任务</li></ol><p>下次会议时间: 下周三</p>',
      tag: 'work',
      createdAt: Date.now() - 172800000,
      updatedAt: Date.now() - 172800000
    },
    {
      title: '灵感：AI 辅助编程',
      content: '<p>想到一个点子：可以用 AI 来自动生成代码注释和单元测试。</p><p><i>待深入研究...</i></p>',
      tag: 'inspiration',
      createdAt: Date.now() - 259200000,
      updatedAt: Date.now() - 259200000
    }
  ];

  for (const note of demoNotes) {
    await dbAdd(note);
  }
  console.log('[Note] Demo notes seeded');
}

// URL 参数处理
function handleUrlParams() {
  const params = new URLSearchParams(window.location.search);
  const noteId = params.get('noteId');
  if (noteId) {
    goDetail(parseInt(noteId));
  }
}

// 初始化入口
async function init() {
  await openDB();
  await seedDemoNotes();
  initEventListeners();
  await loadNotes();
  handleUrlParams();
  console.log('[Note] Notebook app loaded. IndexedDB ready.');
}

init();
