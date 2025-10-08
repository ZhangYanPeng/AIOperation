    
    async def _generate_from_pattern(self, param: Parameter, context: ParameterContext) -> Optional[Dict[str, Any]]:
        """使用模式匹配生成参数值"""
        try:
            # 根据参数名称和描述选择生成器
            generator_key = self._match_generator_key(param.name, param.description, param.format)
            
            if generator_key and generator_key in self.pattern_generators:
                generator = self.pattern_generators[generator_key]
                result = generator(param, context)
                
                if result:
                    return {
                        'value': result['value'],
                        'confidence': result['confidence'],
                        'source': f"Pattern generator: {generator_key}"
                    }
            
            return None
            
        except Exception as e:
            logger.error(f"Pattern generation failed for {param.name}: {e}")
            return None
    
    def _match_generator_key(self, param_name: str, description: str, format_type: str) -> Optional[str]:
        """匹配生成器键"""
        name_lower = param_name.lower()
        desc_lower = description.lower() if description else ""
        fmt_lower = format_type.lower() if format_type else ""
        
        # 基于格式匹配
        if fmt_lower:
            format_mapping = {
                'uuid': 'uuid',
                'email': 'email',
                'date': 'timestamp',
                'datetime': 'timestamp',
                'ipv4': 'ip_address',
                'hostname': 'hostname'
            }
            if fmt_lower in format_mapping:
                return format_mapping[fmt_lower]
        
        # 基于参数名匹配
        if any(keyword in name_lower for keyword in ['ip', 'address']):
            return 'ip_address'
        elif any(keyword in name_lower for keyword in ['host', 'hostname']):
            return 'hostname'
        elif 'port' in name_lower:
            return 'port'
        elif any(keyword in name_lower for keyword in ['user', 'username']):
            return 'username'
        elif any(keyword in name_lower for keyword in ['pass', 'password']):
            return 'password'
        elif 'email' in name_lower:
            return 'email'
        elif any(keyword in name_lower for keyword in ['id', 'uuid', 'guid']):
            return 'uuid'
        elif any(keyword in name_lower for keyword in ['time', 'date', 'timestamp']):
            return 'timestamp'
        elif any(keyword in name_lower for keyword in ['device', 'node']):
            return 'device_id'
        
        return None
    
    # 模式生成器实现
    def _generate_ip_pattern(self, param: Parameter, context: ParameterContext) -> Optional[Dict[str, Any]]:
        """生成IP地址模式"""
        # 基于上下文生成合理的IP
        if context.target_system and 'network_segment' in context.target_system:
            network = context.target_system['network_segment']
            # 生成同网段的IP
            try:
                net = ipaddress.ip_network(network, strict=False)
                # 生成网段内的一个IP
                host_ip = str(net.network_address + 10)  # .10结尾
                return {
                    'value': host_ip,
                    'confidence': 0.7,
                    'source': 'network segment pattern'
                }
            except:
                pass
        
        # 默认生成内网IP
        return {
            'value': '192.168.1.100',
            'confidence': 0.3,
            'source': 'default private IP'
        }
    
    def _generate_hostname_pattern(self, param: Parameter, context: ParameterContext) -> Optional[Dict[str, Any]]:
        """生成主机名模式"""
        # 基于设备类型生成
        device_type = 'server'
        if context.target_system and 'device_type' in context.target_system:
            device_type = context.target_system['device_type']
        
        # 生成格式: {device_type}-{random_suffix}
        suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=4))
        hostname = f"{device_type}-{suffix}"
        
        return {
            'value': hostname,
            'confidence': 0.5,
            'source': 'hostname pattern'
        }
    
    def _generate_port_pattern(self, param: Parameter, context: ParameterContext) -> Optional[Dict[str, Any]]:
        """生成端口号模式"""
        # 根据服务类型生成常见端口
        common_ports = {
            'http': 80,
            'https': 443,
            'ssh': 22,
            'telnet': 23,
            'smtp': 25,
            'dns': 53,
            'snmp': 161,
            'ftp': 21
        }
        
        # 从上下文中查找服务类型
        service_type = None
        if context.problem_description:
            desc_lower = context.problem_description.lower()
            for service, port in common_ports.items():
                if service in desc_lower:
                    service_type = service
                    break
        
        if service_type:
            return {
                'value': common_ports[service_type],
                'confidence': 0.6,
                'source': f'{service_type} service port'
            }
        
        # 默认返回80端口
        return {
            'value': 80,
            'confidence': 0.3,
            'source': 'default HTTP port'
        }
    
    def _generate_username_pattern(self, param: Parameter, context: ParameterContext) -> Optional[Dict[str, Any]]:
        """生成用户名模式"""
        # 常见的管理员用户名
        admin_usernames = ['admin', 'administrator', 'root', 'operator', 'manager']
        
        # 基于设备类型选择
        if context.target_system and 'device_type' in context.target_system:
            device_type = context.target_system['device_type'].lower()
            if 'cisco' in device_type:
                username = 'admin'
            elif 'linux' in device_type:
                username = 'root'
            else:
                username = 'admin'
        else:
            username = 'admin'
        
        return {
            'value': username,
            'confidence': 0.4,
            'source': 'common admin username'
        }
    
    def _generate_password_pattern(self, param: Parameter, context: ParameterContext) -> Optional[Dict[str, Any]]:
        """生成密码模式"""
        # 注意：密码应该从安全配置获取，这里只是示例
        return {
            'value': 'password_placeholder',
            'confidence': 0.1,
            'source': 'password placeholder'
        }
    
    def _generate_email_pattern(self, param: Parameter, context: ParameterContext) -> Optional[Dict[str, Any]]:
        """生成邮箱模式"""
        # 生成示例邮箱
        username = 'user' + ''.join(random.choices(string.digits, k=3))
        domain = 'example.com'
        email = f"{username}@{domain}"
        
        return {
            'value': email,
            'confidence': 0.3,
            'source': 'email pattern'
        }
    
    def _generate_uuid_pattern(self, param: Parameter, context: ParameterContext) -> Optional[Dict[str, Any]]:
        """生成UUID模式"""
        return {
            'value': str(uuid.uuid4()),
            'confidence': 0.8,
            'source': 'UUID generation'
        }
    
    def _generate_timestamp_pattern(self, param: Parameter, context: ParameterContext) -> Optional[Dict[str, Any]]:
        """生成时间戳模式"""
        now = datetime.now()
        
        # 根据参数名称确定格式
        if 'start' in param.name.lower():
            # 开始时间，使用今天开始
            timestamp = now.replace(hour=0, minute=0, second=0, microsecond=0)
        elif 'end' in param.name.lower():
            # 结束时间，使用今天结束
            timestamp = now.replace(hour=23, minute=59, second=59, microsecond=999999)
        else:
            # 当前时间
            timestamp = now
        
        # 根据格式返回
        if param.format and 'date' in param.format.lower():
            value = timestamp.strftime('%Y-%m-%d')
        else:
            value = timestamp.isoformat()
        
        return {
            'value': value,
            'confidence': 0.7,
            'source': 'timestamp generation'
        }
    
    def _generate_device_id_pattern(self, param: Parameter, context: ParameterContext) -> Optional[Dict[str, Any]]:
        """生成设备ID模式"""
        # 生成设备ID格式: DEV-XXXXXXXX
        device_id = 'DEV-' + ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        
        return {
            'value': device_id,
            'confidence': 0.4,
            'source': 'device ID pattern'
        }
    
    async def _generate_random_value(self, param: Parameter) -> Optional[Any]:
        """基于类型随机生成参数值"""
        try:
            if param.type == ParameterType.STRING:
                # 随机字符串
                length = min(param.max_length or 10, 10)
                return ''.join(random.choices(string.ascii_letters + string.digits, k=length))
            
            elif param.type == ParameterType.INTEGER:
                # 随机整数
                min_val = param.minimum or 1
                max_val = param.maximum or 100
                return random.randint(int(min_val), int(max_val))
            
            elif param.type == ParameterType.NUMBER:
                # 随机浮点数
                min_val = param.minimum or 1.0
                max_val = param.maximum or 100.0
                return round(random.uniform(float(min_val), float(max_val)), 2)
            
            elif param.type == ParameterType.BOOLEAN:
                # 随机布尔值
                return random.choice([True, False])
            
            elif param.type == ParameterType.ARRAY:
                # 空数组
                return []
            
            elif param.type == ParameterType.OBJECT:
                # 空对象
                return {}
            
            else:
                return None
                
        except Exception as e:
            logger.error(f"Random value generation failed for {param.name}: {e}")
            return None
    
    async def validate_generated_parameters(
        self, 
        generated_params: Dict[str, GeneratedParameter],
        endpoint: ApiEndpoint
    ) -> Dict[str, GeneratedParameter]:
        """验证生成的参数"""
        validated_params = {}
        
        for param_name, generated_param in generated_params.items():
            # 查找对应的参数定义
            param_def = None
            for param in endpoint.parameters:
                if param.name == param_name:
                    param_def = param
                    break
            
            if not param_def:
                continue
            
            # 验证参数值
            validation_result = self._validate_parameter_value(generated_param.value, param_def)
            
            # 更新验证结果
            generated_param.validation_passed = validation_result['valid']
            if not validation_result['valid']:
                generated_param.error_message = validation_result['error']
                generated_param.confidence = 0.0
            
            validated_params[param_name] = generated_param
        
        return validated_params
    
    def _validate_parameter_value(self, value: Any, param: Parameter) -> Dict[str, Any]:
        """验证单个参数值"""
        try:
            # 空值检查
            if value is None:
                if param.required:
                    return {'valid': False, 'error': f'Required parameter {param.name} is None'}
                else:
                    return {'valid': True, 'error': None}
            
            # 类型检查
            if param.type == ParameterType.STRING:
                if not isinstance(value, str):
                    return {'valid': False, 'error': f'Expected string, got {type(value)}'}
                
                # 长度检查
                if param.min_length and len(value) < param.min_length:
                    return {'valid': False, 'error': f'String too short: {len(value)} < {param.min_length}'}
                if param.max_length and len(value) > param.max_length:
                    return {'valid': False, 'error': f'String too long: {len(value)} > {param.max_length}'}
                
                # 模式检查
                if param.pattern:
                    if not re.match(param.pattern, value):
                        return {'valid': False, 'error': f'String does not match pattern: {param.pattern}'}
            
            elif param.type == ParameterType.INTEGER:
                if not isinstance(value, int):
                    try:
                        value = int(value)
                    except (ValueError, TypeError):
                        return {'valid': False, 'error': f'Cannot convert to integer: {value}'}
                
                # 范围检查
                if param.minimum is not None and value < param.minimum:
                    return {'valid': False, 'error': f'Value too small: {value} < {param.minimum}'}
                if param.maximum is not None and value > param.maximum:
                    return {'valid': False, 'error': f'Value too large: {value} > {param.maximum}'}
            
            elif param.type == ParameterType.NUMBER:
                if not isinstance(value, (int, float)):
                    try:
                        value = float(value)
                    except (ValueError, TypeError):
                        return {'valid': False, 'error': f'Cannot convert to number: {value}'}
                
                # 范围检查
                if param.minimum is not None and value < param.minimum:
                    return {'valid': False, 'error': f'Value too small: {value} < {param.minimum}'}
                if param.maximum is not None and value > param.maximum:
                    return {'valid': False, 'error': f'Value too large: {value} > {param.maximum}'}
            
            elif param.type == ParameterType.BOOLEAN:
                if not isinstance(value, bool):
                    # 尝试转换
                    if isinstance(value, str):
                        if value.lower() in ['true', '1', 'yes', 'on']:
                            value = True
                        elif value.lower() in ['false', '0', 'no', 'off']:
                            value = False
                        else:
                            return {'valid': False, 'error': f'Cannot convert to boolean: {value}'}
                    else:
                        return {'valid': False, 'error': f'Expected boolean, got {type(value)}'}
            
            # 枚举值检查
            if param.enum_values and value not in param.enum_values:
                return {'valid': False, 'error': f'Value not in enum: {value} not in {param.enum_values}'}
            
            return {'valid': True, 'error': None}
            
        except Exception as e:
            return {'valid': False, 'error': f'Validation error: {str(e)}'}
    
    async def get_user_input_requirements(
        self, 
        generated_params: Dict[str, GeneratedParameter]
    ) -> List[Dict[str, Any]]:
        """获取需要用户输入的参数列表"""
        user_input_required = []
        
        for param_name, generated_param in generated_params.items():
            if (generated_param.strategy == ParameterGenerationStrategy.USER_INPUT or 
                not generated_param.validation_passed):
                
                user_input_required.append({
                    'name': param_name,
                    'type': 'string',  # 简化处理
                    'required': True,
                    'description': generated_param.error_message or 'User input required',
                    'current_value': generated_param.value,
                    'confidence': generated_param.confidence
                })
        
        return user_input_required


# 全局实例
_parameter_generator: Optional[ParameterAutoGenerator] = None


def get_parameter_generator() -> ParameterAutoGenerator:
    """获取参数生成器实例"""
    global _parameter_generator
    if _parameter_generator is None:
        _parameter_generator = ParameterAutoGenerator()
    return _parameter_generator