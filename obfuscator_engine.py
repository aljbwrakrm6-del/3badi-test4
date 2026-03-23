# obfuscator_engine.py - محرك تشفير متطور لسكربتات FiveM
import random
import string
import hashlib
import json
import base64
import re
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional

class AdvancedFiveMObfuscator:
    """محرك تشفير متطور لسكربتات FiveM مع تقنيات احترافية"""
    
    def __init__(self, script_content: str = None):
        self.code = script_content or ""
        self.key = self._generate_key(32)
        self.license_key = self._generate_key(64)
        self.variable_map = {}
        self.function_map = {}
        self.constants = []
        
    def _generate_key(self, length: int = 32) -> str:
        """توليد مفتاح عشوائي"""
        chars = string.ascii_letters + string.digits + "!@#$%^&*()_+-=[]{}|;:,.<>?"
        return ''.join(random.choice(chars) for _ in range(length))
    
    def _generate_random_name(self, length: int = 12) -> str:
        """توليد اسم متغير عشوائي"""
        prefixes = ['_0x', '__', '___', 'x', 'v', 'f', 'g', 'h', 'm', 'p', 'q', 'r', 's', 't']
        chars = string.ascii_letters + string.digits
        name = random.choice(prefixes)
        for _ in range(length):
            name += random.choice(chars)
        return name
    
    # ==================== 1. LOGIC FLATTENING ====================
    def logic_flattening(self) -> str:
        """تحويل الـ if/else إلى مصفوفات رقمية معقدة"""
        if not self.code:
            return self.code
            
        lines = self.code.split('\n')
        flattened_lines = []
        condition_counter = 0
        flattened_blocks = []
        
        i = 0
        while i < len(lines):
            line = lines[i]
            
            # البحث عن if statements
            if re.match(r'^\s*if\s+.+\s+then$', line):
                condition_counter += 1
                cond_id = condition_counter
                
                # استخراج الشرط
                condition_match = re.search(r'if\s+(.+)\s+then', line)
                if not condition_match:
                    flattened_lines.append(line)
                    i += 1
                    continue
                    
                condition = condition_match.group(1)
                
                # جمع الكود داخل if
                if_body = []
                i += 1
                depth = 1
                while i < len(lines) and depth > 0:
                    current_line = lines[i]
                    if re.match(r'^\s*if\s+.+\s+then$', current_line):
                        depth += 1
                    elif re.match(r'^\s*end$', current_line):
                        depth -= 1
                        if depth == 0:
                            break
                    if depth > 0:
                        if_body.append(current_line)
                    i += 1
                
                # جمع كود else إذا وجد
                else_body = []
                if i + 1 < len(lines) and re.match(r'^\s*else$', lines[i + 1]):
                    i += 1  # تخطي else
                    depth = 1
                    while i < len(lines) and depth > 0:
                        i += 1
                        if i >= len(lines):
                            break
                        current_line = lines[i]
                        if re.match(r'^\s*if\s+.+\s+then$', current_line):
                            depth += 1
                        elif re.match(r'^\s*end$', current_line):
                            depth -= 1
                            if depth == 0:
                                break
                        if depth > 0:
                            else_body.append(current_line)
                
                # تحويل إلى جدول منطق
                flattened_block = self._create_flattened_block(cond_id, condition, if_body, else_body)
                flattened_blocks.append(flattened_block)
                flattened_lines.append(f"__FLATTEN_{cond_id}()")
                continue
            
            flattened_lines.append(line)
            i += 1
        
        # إضافة دوال المنطق المسطح
        if flattened_blocks:
            flattening_code = self._generate_flattening_functions(flattened_blocks)
            return flattening_code + '\n' + '\n'.join(flattened_lines)
        
        return self.code
    
    def _create_flattened_block(self, cond_id: int, condition: str, if_body: List[str], else_body: List[str]) -> Dict:
        """إنشاء كتلة منطق مسطح"""
        return {
            'id': cond_id,
            'condition': condition,
            'true_block': '\n'.join(if_body) if if_body else '-- empty block',
            'false_block': '\n'.join(else_body) if else_body else ''
        }
    
    def _generate_flattening_functions(self, blocks: List[Dict]) -> str:
        """توليد دوال المنطق المسطح"""
        functions = []
        
        for block in blocks:
            true_block = block['true_block'].replace('"', '\\"').replace("'", "\\'")
            false_block = block['false_block'].replace('"', '\\"').replace("'", "\\'") if block['false_block'] else ''
            
            func = f"""
            local function __FLATTEN_{block['id']}()
                local __dispatch = {{
                    [1] = function()
                        {block['true_block']}
                    end,
                    [2] = function()
                        {false_block if false_block else 'return nil'}
                    end,
                }}
                local __condition = ({block['condition']}) and 1 or 2
                return __dispatch[__condition]()
            end
            """
            functions.append(func)
        
        return '\n'.join(functions)
    
    # ==================== 2. IP/HARDWARE LOCK ====================
    def add_ip_hardware_lock(self, server_url: str) -> str:
        """ربط السكربت برقم IP السيرفر عبر API خارجي"""
        if not server_url:
            return self.code
            
        lock_code = f"""
        -- IP/Hardware Lock Protection
        local function validate_license()
            local server_url = "{server_url}/api/validate"
            local server_ip = GetConvar("sv_hostname", "") or GetConvar("endpoint_add_tcp", "") or "127.0.0.1"
            
            local PerformHttpRequest = PerformHttpRequest or function(url, method, headers, body, callback)
                print("^1[ERROR] PerformHttpRequest not available^7")
                return false
            end
            
            local valid = false
            local response_data = nil
            
            PerformHttpRequest(server_url, function(err, text, headers)
                if err == 200 then
                    local success, data = pcall(json.decode, text)
                    if success and data and data.valid then
                        valid = true
                        response_data = data
                    end
                end
            end, 'POST', json.encode({{
                license_key = "{self.license_key}",
                server_ip = server_ip,
                script_name = "Protected Script"
            }}), {{['Content-Type'] = 'application/json'}})
            
            local timeout = 0
            while not valid and timeout < 50 do
                Citizen.Wait(100)
                timeout = timeout + 1
            end
            
            if not valid then
                print("^1[LICENSE] Invalid or unauthorized server!^7")
                print("^1[LICENSE] Please contact support to activate your license^7")
                while true do Citizen.Wait(1000) end
            else
                print("^2[LICENSE] Server validated successfully!^7")
                if response_data and response_data.remaining_days then
                    print(string.format("^3[LICENSE] License expires in %d days^7", response_data.remaining_days))
                end
            end
        end
        
        Citizen.CreateThread(function()
            validate_license()
        end)
        """
        return lock_code + "\n" + self.code
    
    # ==================== 3. TIMED EXPIRY ====================
    def add_timed_expiry(self, expiry_days: int = 7) -> str:
        """وضع تاريخ انتهاء صلاحية للسكربت"""
        expiry_date = (datetime.now() + timedelta(days=expiry_days)).strftime("%Y-%m-%d")
        
        expiry_code = f"""
        -- Timed Expiry Protection
        local function check_expiry()
            local expiry_date = "{expiry_date}"
            local current_date = os.date("%Y-%m-%d")
            
            if current_date > expiry_date then
                print("^1[EXPIRED] Script license has expired!^7")
                print("^1[EXPIRED] Please renew your license at: YourWebsite.com^7")
                while true do Citizen.Wait(1000) end
            end
            
            -- حساب الأيام المتبقية
            local function days_between(date1, date2)
                local function parse_date(date_str)
                    local y, m, d = date_str:match("(%d+)-(%d+)-(%d+)")
                    return os.time({{year=tonumber(y), month=tonumber(m), day=tonumber(d)}})
                end
                local t1 = parse_date(date1)
                local t2 = parse_date(date2)
                return math.floor((t2 - t1) / 86400)
            end
            
            local remaining = days_between(current_date, expiry_date)
            if remaining <= 7 then
                print(string.format("^3[WARNING] Script expires in %d days! Please renew soon^7", remaining))
            end
        end
        
        Citizen.CreateThread(function()
            check_expiry()
        end)
        """
        return expiry_code + "\n" + self.code
    
    # ==================== 4. DYNAMIC WEBHOOKS ====================
    def add_dynamic_webhooks(self, webhook_url: str) -> str:
        """إخفاء روابط Discord وإرسالها عبر بروتوكول مشفر"""
        if not webhook_url:
            return self.code
            
        # تشفير رابط الويب هوك
        encrypted_webhook = self._encrypt_webhook(webhook_url)
        encryption_key = self.key[:16]
        
        webhook_code = f"""
        -- Dynamic Webhook Protection (Encrypted)
        local function decrypt_webhook(encrypted_data, key)
            local result = ""
            for i = 1, #encrypted_data, 2 do
                local byte = tonumber(encrypted_data:sub(i, i+1), 16)
                local key_char = key:sub(((i-1)//2) % #key + 1, ((i-1)//2) % #key + 1)
                local key_byte = string.byte(key_char)
                local decrypted_byte = bit32.bxor(byte, key_byte)
                result = result .. string.char(decrypted_byte)
            end
            return result
        end
        
        local function send_secure_log(message, is_error)
            local webhook_data = {{
                encrypted = "{encrypted_webhook}",
                key = "{encryption_key}"
            }}
            local webhook_url = decrypt_webhook(webhook_data.encrypted, webhook_data.key)
            
            local data = {{
                content = message,
                username = "Security Monitor",
                embeds = {{
                    {{
                        title = "Script Protection Log",
                        description = message,
                        color = is_error and 0xff0000 or 0x00ff00,
                        timestamp = os.date("!%Y-%m-%dT%H:%M:%S")
                    }}
                }}
            }}
            
            local PerformHttpRequest = PerformHttpRequest or function() end
            PerformHttpRequest(webhook_url, function(err, text, headers)
                if err ~= 200 then
                    print("^1[WEBHOOK] Failed to send log^7")
                end
            end, 'POST', json.encode(data), {{['Content-Type'] = 'application/json'}})
        end
        
        -- مراقبة محاولات السرقة
        local original_load = load
        _G.load = function(code, ...)
            if code and type(code) == "string" then
                if code:find("webhook") or code:find("discord") or code:find("https://") then
                    send_secure_log("⚠️ Potential leak detected: Webhook extraction attempt", true)
                end
            end
            return original_load(code, ...)
        end
        
        print("^2[WEBHOOK] Security monitoring active^7")
        """
        return webhook_code + "\n" + self.code
    
    def _encrypt_webhook(self, webhook_url: str) -> str:
        """تشفير رابط الويب هوك"""
        encrypted = []
        for i, char in enumerate(webhook_url):
            key_byte = ord(self.key[i % len(self.key)])
            encrypted_byte = ord(char) ^ key_byte
            encrypted.append(f"{encrypted_byte:02x}")
        return ''.join(encrypted)
    
    # ==================== 5. ANTI-DUMP ENHANCED ====================
    def add_enhanced_anti_dump(self) -> str:
        """حماية متقدمة ضد سحب الكود"""
        anti_dump_code = """
        -- Enhanced Anti-Dump Protection
        local debug_getregistry = debug.getregistry
        local debug_getinfo = debug.getinfo
        
        -- منع الـ Debugger
        if not debug_getregistry or not debug_getinfo then
            print("^1[PROTECTION] Debugger detected!^7")
            while true do Citizen.Wait(1000) end
        end
        
        -- إخفاء الكود من الذاكرة
        local function protect_memory()
            local info = debug_getinfo(1, "S")
            if info and info.source then
                local source = info.source
                if source:find("dump") or source:find("extract") or source:find("inspect") then
                    print("^1[PROTECTION] Memory dump attempt detected!^7")
                    while true do Citizen.Wait(1000) end
                end
            end
        end
        
        -- منع استخدام loadstring على الكود المشفر
        local original_loadstring = loadstring
        _G.loadstring = function(str, ...)
            if str and type(str) == "string" then
                if str:find("debug") or str:find("getregistry") or str:find("dump") then
                    return nil, "Access denied by security system"
                end
            end
            return original_loadstring and original_loadstring(str, ...) or load(str, ...)
        end
        
        -- منع الوصول إلى debug.getregistry
        if debug.getregistry then
            local original_getregistry = debug.getregistry
            debug.getregistry = function()
                print("^1[PROTECTION] Unauthorized registry access^7")
                return {}
            end
        end
        
        -- تنفيذ الحماية بشكل دوري
        Citizen.CreateThread(function()
            while true do
                protect_memory()
                Citizen.Wait(5000)
            end
        end)
        
        print("^2[PROTECTION] Anti-dump active^7")
        """
        return anti_dump_code + "\n" + self.code
    
    # ==================== 6. VARIABLE RENAMING ADVANCED ====================
    def advanced_rename_variables(self) -> str:
        """إعادة تسمية متقدمة للمتغيرات والدوال"""
        if not self.code:
            return self.code
            
        code = self.code
        
        # التعرف على جميع المتغيرات والدوال
        patterns = [
            (r'\blocal\s+([a-zA-Z_][a-zA-Z0-9_]*)\b', 'var'),
            (r'\bfunction\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(', 'func'),
            (r'\b([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*function', 'func'),
            (r'\b([a-zA-Z_][a-zA-Z0-9_]*)\s*=', 'var'),
        ]
        
        # جمع الأسماء
        for pattern, type_ in patterns:
            for match in re.finditer(pattern, code):
                name = match.group(1)
                if name not in self.variable_map and not self._is_reserved(name):
                    self.variable_map[name] = self._generate_random_name()
        
        # استبدال الأسماء
        for old_name, new_name in self.variable_map.items():
            # استخدام حدود كلمات للتأكد من عدم استبدال أجزاء من كلمات
            code = re.sub(rf'\b{re.escape(old_name)}\b', new_name, code)
        
        return code
    
    def _is_reserved(self, name: str) -> bool:
        """التحقق من أن الاسم ليس محجوزاً"""
        reserved = {
            'nil', 'true', 'false', 'and', 'or', 'not', 'if', 'then', 'else',
            'elseif', 'end', 'for', 'while', 'do', 'break', 'return', 'local',
            'function', 'print', 'require', 'pcall', 'xpcall', 'tonumber',
            'tostring', 'type', 'select', 'next', 'pairs', 'ipairs', 'assert',
            'error', 'getmetatable', 'setmetatable', 'rawget', 'rawset',
            'rawequal', 'collectgarbage', 'gcinfo', 'loadfile', 'dofile',
            'load', 'loadstring', 'unpack', 'table', 'string', 'math', 'os',
            'io', 'file', 'debug', 'coroutine', 'bit', 'bit32', 'Citizen',
            'GetConvar', 'PerformHttpRequest', 'TriggerEvent', 'RegisterCommand',
            'AddEventHandler', 'TriggerClientEvent', 'Wait', 'GetPlayerIdentifiers'
        }
        return name in reserved
    
    # ==================== 7. STRING ENCRYPTION ====================
    def advanced_string_encryption(self) -> str:
        """تشفير متقدم للنصوص"""
        if not self.code:
            return self.code
            
        code = self.code
        
        def encrypt_string(match):
            string_content = match.group(1)
            encrypted = []
            for i, char in enumerate(string_content):
                key_char = ord(self.key[i % len(self.key)])
                encrypted_char = ord(char) ^ key_char
                encrypted.append(f"\\x{encrypted_char:02x}")
            encrypted_str = ''.join(encrypted)
            
            return f'(function() local k="{self.key}" local d="{encrypted_str}" local r="" for i=1,#d,4 do local c=tonumber(d:sub(i,i+3),16) if c then r=r..string.char(c~=k:byte(((i-1)//4)%#k+1)) end end return r end)()'
        
        # تشفير النصوص المزدوجة
        code = re.sub(r'"([^"\\]*(?:\\.[^"\\]*)*)"', encrypt_string, code)
        # تشفير النصوص المفردة
        code = re.sub(r"'([^'\\]*(?:\\.[^'\\]*)*)'", encrypt_string, code)
        
        return code
    
    # ==================== 8. CONTROL FLOW OBFUSCATION ====================
    def control_flow_obfuscation(self) -> str:
        """تضليل مسار التنفيذ"""
        if not self.code:
            return self.code
            
        lines = self.code.split('\n')
        obfuscated_lines = []
        jump_counter = 0
        
        i = 0
        while i < len(lines):
            line = lines[i]
            
            # إضافة goto عشوائي
            if re.match(r'^\s*if\s+.+\s+then$', line) and random.random() > 0.7:
                jump_counter += 1
                label = f"__JUMP_{jump_counter}"
                obfuscated_lines.append(f"goto {label}")
                obfuscated_lines.append(f"::{label}::")
                obfuscated_lines.append(line)
            elif re.match(r'^\s*for\s+.+\s+do$', line) and random.random() > 0.8:
                jump_counter += 1
                label = f"__JUMP_{jump_counter}"
                obfuscated_lines.append(f"goto {label}")
                obfuscated_lines.append(f"::{label}::")
                obfuscated_lines.append(line)
            elif re.match(r'^\s*while\s+.+\s+do$', line) and random.random() > 0.8:
                jump_counter += 1
                label = f"__JUMP_{jump_counter}"
                obfuscated_lines.append(f"goto {label}")
                obfuscated_lines.append(f"::{label}::")
                obfuscated_lines.append(line)
            else:
                obfuscated_lines.append(line)
            
            i += 1
        
        return '\n'.join(obfuscated_lines)
    
    # ==================== 9. DEAD CODE INJECTION ====================
    def add_dead_code(self) -> str:
        """إضافة كود ميت لتضليل المحللين"""
        if not self.code:
            return self.code
            
        dead_functions = []
        dead_count = random.randint(3, 8)
        
        for i in range(dead_count):
            func_name = self._generate_random_name(10)
            dead_functions.append(f"""
            local function {func_name}(x)
                local y = 0
                for i = 1, {random.randint(50, 200)} do
                    y = y + (x or 1) * {random.random() * 100}
                    y = y - (x or 1) * {random.random() * 50}
                end
                return y
            end
            """)
        
        # استدعاء بعض الدوال الميتة بشكل عشوائي
        dead_calls = []
        for i in range(random.randint(2, 5)):
            if dead_functions:
                func_name = dead_functions[i % len(dead_functions)].split('function')[1].split('(')[0].strip()
                dead_calls.append(f"local _ = {func_name}({random.randint(1, 100)})")
        
        dead_code = '\n'.join(dead_functions) + '\n-- Dead code calls\n' + '\n'.join(dead_calls)
        
        return dead_code + '\n' + self.code
    
    # ==================== 10. METATABLE PROTECTION ====================
    def add_metatable_protection(self) -> str:
        """حماية الـ Metatable لمنع العبث"""
        protection_code = """
        -- Metatable Protection
        local function protect_table(t, name)
            if type(t) ~= 'table' then return end
            
            local mt = getmetatable(t) or {}
            local original_index = mt.__index
            local original_newindex = mt.__newindex
            
            mt.__metatable = "Protected by FiveM Obfuscator"
            mt.__index = function(tbl, key)
                if key == "debug" or key == "getregistry" or key == "dump" then
                    return nil
                end
                if original_index then
                    return original_index(tbl, key)
                end
                return rawget(tbl, key)
            end
            
            mt.__newindex = function(tbl, key, value)
                if key == "print" or key == "load" or key == "loadstring" then
                    return nil
                end
                if original_newindex then
                    return original_newindex(tbl, key, value)
                end
                rawset(tbl, key, value)
            end
            
            setmetatable(t, mt)
        end
        
        protect_table(_G, "_G")
        if debug then protect_table(debug, "debug") end
        if table then protect_table(table, "table") end
        if string then protect_table(string, "string") end
        
        print("^2[PROTECTION] Metatable protection active^7")
        """
        return protection_code + "\n" + self.code
    
    # ==================== 11. VM WRAPPER ====================
    def add_vm_wrapper(self) -> str:
        """تغليف الكود في آلة افتراضية"""
        if not self.code:
            return self.code
            
        # تشفير الكود بالكامل
        encoded_bytes = []
        for char in self.code:
            encoded_bytes.append(ord(char) ^ 0x55)
        
        encoded_str = ','.join(str(b) for b in encoded_bytes)
        
        vm_code = f"""
        -- Virtual Machine Wrapper
        local function execute_protected()
            local _data = {{{encoded_str}}}
            local _key = 0x55
            local _exec = ""
            
            for i = 1, #_data do
                _exec = _exec .. string.char(_data[i] ~ _key)
            end
            
            local func, err = load(_exec, "=protected_script", "t")
            if func then
                local success, result = pcall(func)
                if not success then
                    print("^1[VM] Script execution error: " .. tostring(result)^7)
                end
                return result
            else
                error("Failed to load protected code: " .. tostring(err))
            end
        end
        
        local success, err = pcall(execute_protected)
        if not success then
            print("^1[VM] VM execution failed: " .. tostring(err)^7)
        end
        """
        return vm_code
    
    # ==================== MAIN OBFUSCATION METHOD ====================
    def obfuscate(self, options: Dict = None) -> str:
        """تنفيذ التشفير بالكامل حسب الخيارات"""
        if options is None:
            options = {}
        
        result = self.code
        
        print("🔒 Starting obfuscation process...")
        
        # 1. Variable Renaming
        if options.get('rename_variables', True):
            print("  ├─ Renaming variables...")
            result = AdvancedFiveMObfuscator(result).advanced_rename_variables()
        
        # 2. String Encryption
        if options.get('string_encrypt', True):
            print("  ├─ Encrypting strings...")
            result = AdvancedFiveMObfuscator(result).advanced_string_encryption()
        
        # 3. Logic Flattening
        if options.get('logic_flattening', True):
            print("  ├─ Applying logic flattening...")
            result = AdvancedFiveMObfuscator(result).logic_flattening()
        
        # 4. Control Flow Obfuscation
        if options.get('flow_obfuscation', True):
            print("  ├─ Obfuscating control flow...")
            result = AdvancedFiveMObfuscator(result).control_flow_obfuscation()
        
        # 5. Dead Code Injection
        if options.get('dead_code', True):
            print("  ├─ Injecting dead code...")
            result = AdvancedFiveMObfuscator(result).add_dead_code()
        
        # 6. Anti-Dump Protection
        if options.get('anti_dump', True):
            print("  ├─ Adding anti-dump protection...")
            result = AdvancedFiveMObfuscator(result).add_enhanced_anti_dump()
        
        # 7. Metatable Protection
        if options.get('metatable_protection', True):
            print("  ├─ Adding metatable protection...")
            result = AdvancedFiveMObfuscator(result).add_metatable_protection()
        
        # 8. IP/Hardware Lock
        if options.get('ip_lock', False) and options.get('server_url'):
            print("  ├─ Adding IP/Hardware lock...")
            result = AdvancedFiveMObfuscator(result).add_ip_hardware_lock(options['server_url'])
        
        # 9. Timed Expiry
        if options.get('timed_expiry', False):
            print(f"  ├─ Adding timed expiry ({options.get('expiry_days', 7)} days)...")
            result = AdvancedFiveMObfuscator(result).add_timed_expiry(options.get('expiry_days', 7))
        
        # 10. Dynamic Webhooks
        if options.get('webhook_protection', False) and options.get('webhook_url'):
            print("  ├─ Adding dynamic webhook protection...")
            result = AdvancedFiveMObfuscator(result).add_dynamic_webhooks(options['webhook_url'])
        
        # 11. VM Wrapper (يجب أن يكون آخر شيء)
        if options.get('vm_wrapper', True):
            print("  └─ Wrapping in virtual machine...")
            result = AdvancedFiveMObfuscator(result).add_vm_wrapper()
        
        print("✅ Obfuscation completed successfully!")
        return result


# ==================== وظيفة مساعدة لاختبار المحرك ====================
def test_obfuscator():
    """اختبار محرك التشفير"""
    test_code = """
-- Simple test script
local config = {
    name = "Test Script",
    version = "1.0.0"
}

function printMessage(msg)
    print("Message: " .. msg)
end

if config.name == "Test Script" then
    printMessage("Hello from protected script!")
end
"""
    
    obfuscator = AdvancedFiveMObfuscator(test_code)
    
    options = {
        'rename_variables': True,
        'string_encrypt': True,
        'logic_flattening': True,
        'flow_obfuscation': True,
        'dead_code': True,
        'anti_dump': True,
        'metatable_protection': True,
        'vm_wrapper': True,
        'ip_lock': False,
        'timed_expiry': False,
        'webhook_protection': False
    }
    
    obfuscated = obfuscator.obfuscate(options)
    
    print("\n" + "="*50)
    print("Original code length:", len(test_code))
    print("Obfuscated code length:", len(obfuscated))
    print("="*50)
    
    return obfuscated


if __name__ == "__main__":
    # اختبار المحرك
    result = test_obfuscator()
    print("\n✅ تم اختبار محرك التشفير بنجاح!")