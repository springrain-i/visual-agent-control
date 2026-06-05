// ==================== 全局状态 + 工具函数 ====================
const state = {
  currentView: 'inbox',
  currentFolder: 'inbox',
  currentEmailId: null,
  searchQuery: '',
  sortBy: 'time',
  page: 1,
  pageSize: 10,
  selectedIds: new Set(),
  attachments: []
};

const folderNames = {
  inbox: '收件箱', sent: '已发送', draft: '草稿箱', spam: '垃圾邮件', trash: '垃圾桶'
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
  const now = new Date();
  const pad = n => String(n).padStart(2, '0');
  const timeStr = `${pad(d.getHours())}:${pad(d.getMinutes())}`;
  if (d.toDateString() === now.toDateString()) return timeStr;
  const yesterday = new Date(now);
  yesterday.setDate(yesterday.getDate() - 1);
  if (d.toDateString() === yesterday.toDateString()) return '昨天';
  return `${d.getMonth()+1}/${d.getDate()} ${timeStr}`;
}

function formatFullDate(timestamp) {
  if (!timestamp) return '-';
  const d = new Date(timestamp);
  const pad = n => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

// ==================== HTML 转义 ====================
function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text || '';
  return div.innerHTML;
}

// ==================== 邮箱列表格式化 ====================
function formatEmailList(emails) {
  if (!emails || emails.length === 0) return '';
  return emails.map(e => escapeHtml(e)).join('; ');
}

function extractEmails(str) {
  if (!str) return [];
  return str.split(/[,;，；]/).map(s => s.trim()).filter(s => s.length > 0);
}

// ==================== 文件大小格式化 ====================
function formatFileSize(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / 1048576).toFixed(1) + ' MB';
}

// ==================== 种子数据 ====================
function getSeedEmails() {
  const now = Date.now();
  const h = 3600000;
  return [
    {
      from: 'admin@company.com', to: ['user@example.com'], cc: [], bcc: [],
      subject: '欢迎使用企业邮箱系统',
      body: '<p>欢迎使用我们的企业邮箱系统！</p><p>您可以通过左侧文件夹导航来管理邮件。</p><ul><li>收件箱：查看收到的邮件</li><li>已发送：查看已发送的邮件</li><li>草稿箱：保存未完成的邮件</li></ul><p>如有问题请联系管理员。</p>',
      sentAt: now - 24*h, isRead: true, isDeleted: false, folder: 'inbox', parentId: null,
      attachments: [{ name: '使用指南.pdf', size: 204800 }]
    },
    {
      from: 'hr@company.com', to: ['user@example.com'], cc: ['manager@company.com'], bcc: [],
      subject: '【通知】2026年度体检安排',
      body: '<p>各位同事：</p><p>2026年度员工体检安排如下：</p><ol><li>时间：6月15日-6月20日</li><li>地点：市中心医院体检中心</li><li>请携带工牌和身份证</li></ol><p>请各部门合理安排工作时间。</p><p><b>人力资源部</b></p>',
      sentAt: now - 12*h, isRead: false, isDeleted: false, folder: 'inbox', parentId: null,
      attachments: [{ name: '体检时间表.xlsx', size: 45000 }, { name: '注意事项.docx', size: 28000 }]
    },
    {
      from: 'dev@company.com', to: ['user@example.com', 'team@company.com'], cc: [], bcc: [],
      subject: '项目进度更新 - 前端重构',
      body: '<p>大家好，</p><p>前端重构项目当前进度如下：</p><ul><li>已完成：组件库搭建、样式系统</li><li>进行中：页面迁移、API对接</li><li>待开始：性能优化、测试覆盖</li></ul><p>预计本周末完成第一阶段。</p>',
      sentAt: now - 6*h, isRead: false, isDeleted: false, folder: 'inbox', parentId: null,
      attachments: []
    },
    {
      from: 'newsletter@tech.com', to: ['user@example.com'], cc: [], bcc: [],
      subject: '每周技术精选 - 第24期',
      body: '<p>本周精选文章：</p><ol><li>2026年前端趋势分析</li><li>IndexedDB 最佳实践</li><li>WebAssembly 入门教程</li></ol><p>感谢订阅！</p>',
      sentAt: now - 3*h, isRead: true, isDeleted: false, folder: 'inbox', parentId: null,
      attachments: []
    },
    {
      from: 'user@example.com', to: ['client@partner.com'], cc: [], bcc: [],
      subject: 'Re: 合作方案确认',
      body: '<p>您好，</p><p>合作方案已收到，我们对以下内容确认无误：</p><ul><li>项目范围</li><li>交付时间</li><li>付款方式</li></ul><p>期待合作！</p>',
      sentAt: now - 48*h, isRead: true, isDeleted: false, folder: 'sent', parentId: null,
      attachments: [{ name: '合同草案.pdf', size: 512000 }]
    },
    {
      from: 'user@example.com', to: ['team@company.com'], cc: [], bcc: [],
      subject: 'Q3 季度计划草稿',
      body: '<p>各位，</p><p>以下是Q3季度计划的初稿，请大家审阅并提出建议。</p><p><i>（待补充具体内容）</i></p>',
      sentAt: now - 2*h, isRead: true, isDeleted: false, folder: 'draft', parentId: null,
      attachments: []
    },
    {
      from: 'spam@unknown.com', to: ['user@example.com'], cc: [], bcc: [],
      subject: '恭喜您中奖了！点击领取',
      body: '<p>恭喜！您已被抽中为幸运用户...</p>',
      sentAt: now - 72*h, isRead: false, isDeleted: false, folder: 'spam', parentId: null,
      attachments: []
    },
    {
      from: 'finance@company.com', to: ['user@example.com'], cc: [], bcc: [],
      subject: '6月工资条已生成',
      body: '<p>您的6月份工资条已生成，请登录系统查看。</p><p><b>财务部</b></p>',
      sentAt: now - 1*h, isRead: false, isDeleted: false, folder: 'inbox', parentId: null,
      attachments: [{ name: '工资条_202606.pdf', size: 89000 }]
    }
  ];
}
