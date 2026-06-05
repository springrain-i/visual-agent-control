// ==================== 主页逻辑 ====================

// 渲染主页商品
function renderHome(sortType = 'default') {
  let products = DB.getAll();

  // 排序
  if (sortType === 'price-asc') {
    products.sort((a, b) => a.price - b.price);
  } else if (sortType === 'price-desc') {
    products.sort((a, b) => b.price - a.price);
  }

  products = products.slice(0, 12);
  const container = document.getElementById('homeProducts');

  if (!container) return;

  container.innerHTML = products.map(p => `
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

// 排序商品
function sortProducts(sortType) {
  document.querySelectorAll('.sort-btn').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.sort === sortType);
  });
  renderHome(sortType);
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
  renderHome();
}

// 启动
init();
