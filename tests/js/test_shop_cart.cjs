// Run with: node addons/web_taller4/tests/js/test_shop_cart.cjs
// Exercise our native-widget integration without a browser or a DOM emulator.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const sale = {};
const calls = [];
const updates = [];
const selected = [{product_id: 42, quantity: 2, unique_id: 'main',
    product_custom_attribute_values: [{custom_value: 'Iniciales'}],
    no_variant_attribute_values: [{value: 7}]}];
let modal;
let rejectSave = false;
class OptionalProductsModal {
    constructor(parent, options) {
        this.options = options;
        this.handlers = {};
        modal = this;
    }
    on(name, context, callback) { this.handlers[name] = callback.bind(context); }
    open() { return this; }
    opened() { return Promise.resolve(); }
    getAndCreateSelectedProducts() { return Promise.resolve(selected); }
}
const sandbox = {
    publicWidget: {registry: {WebsiteSale: {include: methods => Object.assign(sale, methods)}},
        Widget: {extend: methods => methods}},
    OptionalProductsModal,
    ajax: {post: async (route, params) => {
        if (rejectSave) { throw new Error('Network failure'); }
        calls.push({route, params});
        return '3';
    }},
};
const source = fs.readFileSync(path.resolve(__dirname, '../../static/src/js/shop/t4_products.js'), 'utf8')
    .replace(/^import .*;\r?$/gm, '').replace(/^export default .*;\r?$/gm, '');
vm.runInNewContext(source, sandbox);

async function run() {
    assert.equal(typeof sale._onProductReady, 'function', 'Native sale widget must be extended');
    let delegated = 0;
    const base = {
        _super() { delegated++; return 'native'; },
        el: {classList: {contains: () => false}, closest: () => null},
        _t4IsListing: sale._t4IsListing,
    };
    assert.equal(sale._onProductReady.call(base), 'native', 'Other sites keep native behavior');
    assert.equal(delegated, 1);
    base.stayOnPageOption = false;
    base.forceDialog = true;
    sale.getRedirectOption.call(base);
    assert.equal(base.stayOnPageOption, false, 'Other sites retain their redirect preference');
    assert.equal(base.forceDialog, true);
    assert.equal(sale._addToCartInPage.call(base, {}), 'native', 'Other sites retain the native cart RPC');

    let submitted = 0;
    const listing = Object.assign({}, sale, {
        _super() { this.stayOnPageOption = false; this.forceDialog = true; },
        el: {classList: {contains: name => name === 't4-shop'}, closest: () => ({})},
        $form: {attr: () => '1'}, rootProduct: {product_id: 42, quantity: 1},
        _getContext: () => ({}), _submitForm: () => { submitted++; },
        _t4UpdateCart: data => updates.push(data),
        _t4ShowWarning: text => calls.push({warning: text}),
    });
    sale.getRedirectOption.call(listing);
    assert.equal(listing.stayOnPageOption, true);
    assert.equal(listing.forceDialog, false);
    await sale._onProductReady.call(listing);
    assert.equal(modal.options.isWebsite, true);
    assert.equal(modal.options.forceDialog, true, 'No-variant/custom choices must open the chooser too');
    assert.equal(calls.length, 0, 'Opening a chooser cannot add anything');
    assert.equal(modal.handlers.back, undefined, 'Cancel must not add to cart');
    modal.handlers.options_empty();
    assert.equal(submitted, 1, 'Simple products use the native add path');
    await modal.handlers.confirm();
    assert.equal(calls[0].route, '/shop/cart/update_option');
    assert.deepEqual(JSON.parse(calls[0].params.product_and_options), selected,
        'Preserve configured values, quantities and optional-product hierarchy');
    assert.equal(updates[0].cart_quantity, 3);

    const rpc = [];
    listing._rpc = async request => { rpc.push(request); return {cart_quantity: 4}; };
    await sale._addToCartInPage.call(listing, {product_id: 42, add_qty: 1});
    assert.equal(rpc[0].params.force_create, true, 'A first purchase must create a cart');
    assert.equal(rpc[0].route, '/shop/cart/update_json');
    assert.equal(updates.at(-1).cart_quantity, 4);

    rejectSave = true;
    await modal.handlers.confirm();
    assert.ok(calls.at(-1).warning, 'A failed configured purchase needs visible feedback');
    assert.equal(updates.length, 2, 'A failed purchase cannot report a new cart count');

    const counter = {textContent: '', classList: {toggle(name, value) { this.hidden = value; }}};
    const feedback = {textContent: ''};
    const events = [];
    const saved = [];
    sandbox.document = {querySelectorAll: () => [counter]};
    sandbox.sessionStorage = {setItem: (...args) => saved.push(args)};
    sandbox.CustomEvent = class { constructor(type, options) { this.type = type; this.detail = options.detail; } };
    const dom = {el: {querySelector: () => feedback, dispatchEvent: event => events.push(event)},
        _t4ShowWarning: sale._t4ShowWarning};
    sale._t4UpdateCart.call(dom, {cart_quantity: 5, warning: 'Stock limitado'});
    assert.equal(counter.textContent, 5);
    assert.equal(counter.classList.hidden, false);
    assert.equal(feedback.textContent, 'Stock limitado');
    assert.equal(saved[0][0], 'website_sale_cart_quantity');
    assert.equal(events[0].type, 't4:cart-updated');

    sandbox.sessionStorage.setItem = () => { throw new Error('Storage unavailable'); };
    sale._t4UpdateCart.call(dom, {cart_quantity: 0});
    assert.equal(counter.textContent, '');
    assert.equal(counter.classList.hidden, true);
    assert.equal(feedback.textContent, '');
    assert.equal(events.length, 2, 'Blocked browser storage cannot hide a valid cart update');

    let productDelegated = false;
    const productPage = Object.assign({}, listing, {
        el: {classList: {contains: () => false}, closest: () => ({})},
        _super() { productDelegated = true; },
    });
    await sale._onProductReady.call(productPage);
    assert.equal(productDelegated, false, 'Product-page optional choices must use the same cancel-safe notice flow');
    console.log('Shop cart integration: 10 behavioral checks passed');
}
run().catch(error => { console.error(error); process.exitCode = 1; });
