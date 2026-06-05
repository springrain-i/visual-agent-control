// ==================== 工具函数模块 ====================

// 显示Toast提示
function showToast(message, type = 'success') {
  const container = document.getElementById('toastContainer');
  if (!container) return;
  
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(-20px)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 2000);
}

// 获取URL参数
function getUrlParams() {
  const hash = window.location.hash.slice(1);
  const [path, queryString] = hash.split('?');
  const params = {};
  
  if (queryString) {
    queryString.split('&').forEach(pair => {
      const [key, value] = pair.split('=');
      if (key && value) {
        params[key] = decodeURIComponent(value);
      }
    });
  }
  
  return { path: path || 'home', params };
}

// 导航到指定页面
function navigateTo(page, params = {}) {
  let hash = page;
  const queryParams = [];
  
  for (const [key, value] of Object.entries(params)) {
    queryParams.push(`${key}=${encodeURIComponent(value)}`);
  }
  
  if (queryParams.length > 0) {
    hash += '?' + queryParams.join('&');
  }
  
  window.location.hash = hash;
}

