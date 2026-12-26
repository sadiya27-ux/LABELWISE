const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const { validationMessage } = require('../app/static/js/auth-form.js');

test('registration validation follows server rules, including confirmation', () => {
    assert.match(validationMessage('name', ' A ', {}, 'register'), /between 2 and 100/);
    assert.match(validationMessage('email', 'invalid', {}, 'register'), /valid email address/);
    assert.match(validationMessage('password', 'weakpassword', {}, 'register'), /uppercase/);
    assert.match(validationMessage('confirm_password', 'NoMatch1!', {password: 'ValidPass1!'}, 'register'), /do not match/);
    assert.equal(validationMessage('email', ' student@example.com ', {}, 'register'), '');
    assert.equal(validationMessage('password', 'ValidPass1!', {}, 'register'), '');
    assert.equal(validationMessage('confirm_password', 'ValidPass1!', {password: 'ValidPass1!'}, 'register'), '');
});
test('login does not impose new strength rules on existing passwords', () => {
    assert.equal(validationMessage('password', 'legacy', {}, 'login'), '');
    assert.match(validationMessage('password', '', {}, 'login'), /enter your password/);
    assert.match(validationMessage('email', '', {}, 'login'), /enter your email/);
});

function mount(mode) {
    const byId = new Map();
    const make = tag => {
        const attributes = new Map();
        const handlers = new Map();
        return {
            tag, children: [], hidden: false, id: '', value: '',
            setAttribute(key,value) { attributes.set(key,value); },
            getAttribute(key) { return attributes.get(key) || null; },
            removeAttribute(key) { attributes.delete(key); },
            append(child) { this.children.push(child); if(child.id) byId.set(child.id,child); },
            addEventListener(event,fn) { handlers.set(event,fn); },
            trigger(event,arg) { handlers.get(event)?.(arg); },
            focus() { this.focused = true; },
            set textContent(value) { this.text = value; this.children = []; },
            get textContent() { return this.text || this.children.map(x=>x.textContent).join(''); },
        };
    };
    const fields = (mode==='register'?['name','email','password','confirm_password']:['email','password']).map(name => {
        const element = make('input'), wrapper=make('div');
        element.name=name;
        element.closest=()=>wrapper;
        if(mode==='register' && name==='password') element.setAttribute('aria-describedby','password-requirements');
        return element;
    });
    const form=make('form');
    form.dataset={authForm:mode};
    form.querySelectorAll=()=>fields;
    const document={ querySelector:()=>form, getElementById:id=>byId.get(id), createElement:make };
    vm.runInNewContext(fs.readFileSync(require.resolve('../app/static/js/auth-form.js'),'utf8'),{document});
    const submit=()=>{const event={prevented:false,preventDefault(){this.prevented=true;}};form.trigger('submit',event);return event;};
    return {find:name=>fields.find(field=>field.name===name),box:id=>byId.get(id),submit};
}

test('empty form is stopped, field errors associated, focus moved to first field, correction clears error', () => {
    const form=mount('register');
    assert.equal(form.submit().prevented,true);
    assert.equal(form.find('name').focused,true);
    for(const field of ['name','email','password','confirm_password']){
        assert.equal(form.find(field).getAttribute('aria-invalid'),'true');
        assert.match(form.find(field).getAttribute('aria-describedby'),new RegExp(field+'-errors'));
        assert.equal(form.box(field+'-errors').hidden,false);
    }
    form.find('name').value='Test Student';form.find('name').trigger('input');
    assert.equal(form.find('name').getAttribute('aria-invalid'),'false');
    assert.equal(form.box('name-errors').hidden,true);
    form.find('email').value='student@example.com';
    form.find('password').value='ValidPass1!';
    form.find('confirm_password').value='ValidPass1!';
    assert.equal(form.submit().prevented,false);
    assert.equal(form.find('password').getAttribute('aria-describedby'),'password-requirements');
    form.find('password').value='Different1!';form.find('password').trigger('input');
    assert.equal(form.find('confirm_password').getAttribute('aria-invalid'),'true');
    assert.match(form.box('confirm_password-errors').textContent,/do not match/);
});
