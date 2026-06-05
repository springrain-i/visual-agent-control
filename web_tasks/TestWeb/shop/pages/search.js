// ==================== 搜索页逻辑 ====================

// 渲染搜索结果
function renderSearch(keyword) {
  const results = DB.search(keyword);
  const container = document.getElementById('searchResults');
  const noResults = document.getElementById('noResults');
  
  document.getElementById('searchKeyword').textContent = keyword;
  document.getElementById('searchCount').textContent = `找到 ${results.length} 件相关商品`;
  
  if (results.length === 0) {
    container.innerHTML = '';
    noResults.style.display = 'block';
  } else {
    noResults.style.display = 'none';
    container.innerHTML = results.map(p => `
      <div class="product-card" onclick="viewProduct(${p.id})">
        <img src="${p.image}" alt="${p.name}">
        <div class="info">
          <div class="title">${p.name}</div>
          <div class="price">¥${p.price}</div>
          <button class="view-btn" onclick="event.stopPropagation(); viewProduct(${p.id})">
            <i class="fas fa-eye"></i> 查看详情
          </button>
        </div>
      </div>
    `).join('');
  }
}

// 查看商品详情
function viewProduct(productId) {
  window.location.href = `product.html?id=${productId}`;
}

// 搜索框回车事件
function handleSearchEnter(event) {
  if (event.key === 'Enter') {
    const keyword = event.target.value.trim();
    if (keyword) {
      window.location.href = `search.html?q=${encodeURIComponent(keyword)}`;
    }
  }
}

// 页面初始化
function init() {
  DB.init();
  Cart.updateBadge();
  
  // 获取URL参数
  const urlParams = new URLSearchParams(window.location.search);
  const keyword = urlParams.get('q');
  
  if (keyword) {
    renderSearch(keyword);
  }
}

// 启动
init();
