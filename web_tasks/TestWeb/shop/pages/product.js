// ==================== 商品详情页逻辑 ====================

// 渲染商品详情
function renderProductDetail(productId) {
  const product = DB.getById(productId);
  const container = document.getElementById('productDetail');
  
  if (!product) {
    container.innerHTML = '<p style="text-align:center;padding:40px;">商品不存在</p>';
    return;
  }

  const specsHtml = Object.entries(product.specs).map(([key, value]) => 
    `<tr><th>${key}</th><td>${value}</td></tr>`
  ).join('');

  container.innerHTML = `
    <button class="back-btn" onclick="history.back()">
      <i class="fas fa-arrow-left"></i> 返回
    </button>
    <div class="content">
      <div class="image-section">
        <img src="${product.image}" alt="${product.name}">
      </div>
      <div class="info-section">
        <h1>${product.name}</h1>
        <div class="price-tag">¥${product.price}</div>
        <p class="description">${product.description}</p>
        <table class="specs-table">
          ${specsHtml}
        </table>
        <button class="add-cart-btn" onclick="addToCart(${product.id})">
          <i class="fas fa-cart-plus"></i> 加入购物车
        </button>
      </div>
    </div>
  `;
}

// 加入购物车
function addToCart(productId) {
  Cart.add(productId);
  Cart.updateBadge();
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
  const productId = urlParams.get('id');
  
  if (productId) {
    renderProductDetail(productId);
  }
}

// 启动
init();
