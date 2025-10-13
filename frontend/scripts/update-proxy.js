const fs = require('fs');
const path = require('path');

// 读取环境变量
require('dotenv').config();

// 从环境变量获取代理目标
const proxyTarget = process.env.REACT_APP_PROXY_TARGET || 'http://localhost:8000';

// 读取package.json
const packagePath = path.join(__dirname, '..', 'package.json');
const packageJson = JSON.parse(fs.readFileSync(packagePath, 'utf8'));

// 更新proxy配置
packageJson.proxy = proxyTarget;

// 写回package.json
fs.writeFileSync(packagePath, JSON.stringify(packageJson, null, 2));

console.log(`✅ 代理配置已更新为: ${proxyTarget}`);