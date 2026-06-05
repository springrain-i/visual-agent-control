// ==================== 全局状态管理 + 工具函数 ====================
const state = {
  currentView: 'dashboard',
  currentNoteId: null,
  currentTag: 'all',
  searchQuery: '',
  page: 1,
  pageSize: 5,
  selectedTag: 'personal'
};

const tagMap = {
  work: { label: '💼 工作', class: 'tag-work' },
  personal: { label: '👤 个人', class: 'tag-personal' },
  inspiration: { label: '💡 灵感', class: 'tag-inspiration' }
};

// ==================== TOAST ====================
function showToast(message, type = 'success') {
  const container = document.getElementById('toastContainer');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 3000);
}

// ==================== 日期格式化 ====================
function formatDate(timestamp) {
  if (!timestamp) return '-';
  const d = new Date(timestamp);
  const pad = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

// ==================== HTML 转义 ====================
function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// ==================== 标签选择 ====================
function selectTag(tag) {
  state.selectedTag = tag;
  document.querySelectorAll('#tagOptions .tag-option').forEach(el => {
    el.classList.toggle('selected', el.dataset.tag === tag);
  });
}
