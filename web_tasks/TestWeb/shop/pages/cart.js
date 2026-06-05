// ==================== 购物车页逻辑 ====================

// 渲染购物车
function renderCart() {
  const items = Cart.getItems();
  const products = DB.getAll();
  const container = document.getElementById('cartItemsList');
  
  if (items.length === 0) {
    container.innerHTML = `
      <div class="cart-empty">
        <i class="fas fa-shopping-cart"></i>
        <p>购物车是空的</p>
        <button class="btn btn-primary" style="margin-top:16px;" onclick="window.location.href='index.html'">
          去逛逛
        </button>
      </div>
    `;
    document.getElementById('cartTotal').textContent = '¥0';
    document.getElementById('submitOrderBtn').disabled = true;
    return;
  }

  container.innerHTML = items.map(item => {
    const product = products.find(p => p.id === item.productId);
    if (!product) return '';
    
    return `
      <div class="cart-item">
        <img src="${product.image}" alt="${product.name}">
        <div class="item-info">
          <div class="item-name">${product.name}</div>
          <div class="item-price">¥${product.price}</div>
          <div class="quantity-control">
            <button onclick="updateCartItem(${product.id}, ${item.quantity - 1})">-</button>
            <span>${item.quantity}</span>
            <button onclick="updateCartItem(${product.id}, ${item.quantity + 1})">+</button>
            <button class="delete-btn" onclick="removeCartItem(${product.id})">
              <i class="fas fa-trash"></i> 删除
            </button>
          </div>
        </div>
      </div>
    `;
  }).join('');

  document.getElementById('cartTotal').textContent = `¥${Cart.getTotal()}`;
  document.getElementById('submitOrderBtn').disabled = false;
  validateCheckoutForm();
}

// 更新购物车商品数量
function updateCartItem(productId, newQuantity) {
  Cart.updateQuantity(productId, newQuantity);
  renderCart();
  Cart.updateBadge();
}

// 删除购物车商品
function removeCartItem(productId) {
  Cart.remove(productId);
  renderCart();
  Cart.updateBadge();
}

// 验证结账表单
function validateCheckoutForm() {
  const name = document.getElementById('addrName').value.trim();
  const phone = document.getElementById('addrPhone').value.trim();
  const detail = document.getElementById('addrDetail').value.trim();
  const items = Cart.getItems();
  
  const nameValid = name.length >= 2;
  const phoneValid = /^1[3-9]\d{9}$/.test(phone);
  const detailValid = detail.length >= 5;
  const hasItems = items.length > 0;
  
  document.getElementById('submitOrderBtn').disabled = !(nameValid && phoneValid && detailValid && hasItems);
}

// 表单输入监听
function initFormValidation() {
  document.getElementById('addrName').addEventListener('input', function() {
    const name = this.value.trim();
    const error = document.getElementById('addrNameError');
    
    if (name.length > 0 && name.length < 2) {
      error.textContent = '⚠️ 姓名至少2个字符';
      error.classList.add('show');
    } else {
      error.classList.remove('show');
    }
    validateCheckoutForm();
  });

  document.getElementById('addrPhone').addEventListener('input', function() {
    const phone = this.value.trim();
    const error = document.getElementById('addrPhoneError');
    
    if (phone.length > 0 && !/^1[3-9]\d{9}$/.test(phone)) {
      error.textContent = '⚠️ 请输入正确的手机号';
      error.classList.add('show');
    } else {
      error.classList.remove('show');
    }
    validateCheckoutForm();
  });

  document.getElementById('addrDetail').addEventListener('input', function() {
    const detail = this.value.trim();
    const error = document.getElementById('addrDetailError');
    
    if (detail.length > 0 && detail.length < 5) {
      error.textContent = '⚠️ 地址至少5个字符';
      error.classList.add('show');
    } else {
      error.classList.remove('show');
    }
    validateCheckoutForm();
  });
}

// 提交订单
function submitOrder() {
  const btn = document.getElementById('submitOrderBtn');
  if (btn.disabled) return;
  
  // 显示成功模态框
  document.getElementById('orderOverlay').classList.add('show');
  document.getElementById('orderModal').classList.add('show');
  
  // 清空购物车
  Cart.clear();
  Cart.updateBadge();
  
  // 清空表单
  document.getElementById('addrName').value = '';
  document.getElementById('addrPhone').value = '';
  document.getElementById('addrDetail').value = '';
  
  showToast('🎉 订单已提交！', 'success');
}

// 关闭订单模态框
function closeOrderModal() {
  document.getElementById('orderOverlay').classList.remove('show');
  document.getElementById('orderModal').classList.remove('show');
  window.location.href = 'index.html';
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
  renderCart();
  initFormValidation();
}

// 启动
init();
