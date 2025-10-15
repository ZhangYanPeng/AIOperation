#!/usr/bin/env python3
"""
零硬编码合规性检查工具
用于验证代码是否符合零硬编码原则
"""
import ast
import os
import re
from typing import List, Dict, Any, Tuple
from pathlib import Path


class HardcodeViolation:
    """硬编码违规记录"""
    
    def __init__(
        self,
        file_path: str,
        line_number: int,
        violation_type: str,
        description: str,
        code_snippet: str
    ):
        self.file_path = file_path
        self.line_number = line_number
        self.violation_type = violation_type
        self.description = description
        self.code_snippet = code_snippet
    
    def __str__(self):
        return f"[{self.violation_type}] {self.file_path}:{self.line_number}\n  {self.description}\n  Code: {self.code_snippet}"


class HardcodeComplianceChecker:
    """零硬编码合规性检查器"""
    
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.violations: List[HardcodeViolation] = []
        
        # 违规模式定义
        self.violation_patterns = {
            "诊断步骤硬编码": {
                "pattern": r'(steps|diagnosis_steps)\s*=\s*\[',
                "description": "禁止硬编码诊断步骤列表"
            },
            "判断规则硬编码": {
                "pattern": r'if\s+(\w+)\s*([><=!]+)\s*(\d+\.?\d*)',
                "description": "禁止硬编码业务判断阈值",
                "whitelist": ["timeout", "max_retries", "port"]  # 技术参数白名单
            },
            "参数映射硬编码": {
                "pattern": r'(param_mapping|parameter_map)\s*=\s*\{',
                "description": "禁止硬编码参数映射字典"
            },
            "默认值硬编码": {
                "pattern": r'DEFAULT_\w+\s*=\s*["\']?[^"\'\n]+',
                "description": "禁止硬编码业务相关默认值",
                "whitelist": ["DEFAULT_TIMEOUT", "DEFAULT_RETRY", "DEFAULT_PORT"]
            },
            "业务文本硬编码": {
                "min_chinese_length": 50,
                "description": "禁止硬编码长业务文本（超过50字）"
            }
        }
    
    def check_file(self, file_path: Path) -> List[HardcodeViolation]:
        """检查单个文件"""
        violations = []
        
        if not file_path.suffix == '.py':
            return violations
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.split('\n')
            
            # 1. 检查诊断步骤硬编码
            violations.extend(self._check_diagnosis_steps(file_path, lines))
            
            # 2. 检查判断规则硬编码
            violations.extend(self._check_judgment_rules(file_path, lines))
            
            # 3. 检查参数映射硬编码
            violations.extend(self._check_parameter_mapping(file_path, lines))
            
            # 4. 检查默认值硬编码
            violations.extend(self._check_default_values(file_path, lines))
            
            # 5. 检查业务文本硬编码
            violations.extend(self._check_business_text(file_path, lines))
            
            # 6. AST检查（更深入的代码分析）
            violations.extend(self._check_ast(file_path, content))
            
        except Exception as e:
            print(f"检查文件失败 {file_path}: {e}")
        
        return violations
    
    def _check_diagnosis_steps(
        self,
        file_path: Path,
        lines: List[str]
    ) -> List[HardcodeViolation]:
        """检查诊断步骤硬编码"""
        violations = []
        pattern = self.violation_patterns["诊断步骤硬编码"]["pattern"]
        
        for i, line in enumerate(lines):
            if re.search(pattern, line):
                # 排除注释行
                if line.strip().startswith('#'):
                    continue
                
                violations.append(HardcodeViolation(
                    file_path=str(file_path),
                    line_number=i + 1,
                    violation_type="诊断步骤硬编码",
                    description=self.violation_patterns["诊断步骤硬编码"]["description"],
                    code_snippet=line.strip()
                ))
        
        return violations
    
    def _check_judgment_rules(
        self,
        file_path: Path,
        lines: List[str]
    ) -> List[HardcodeViolation]:
        """检查判断规则硬编码"""
        violations = []
        pattern = self.violation_patterns["判断规则硬编码"]["pattern"]
        whitelist = self.violation_patterns["判断规则硬编码"]["whitelist"]
        
        for i, line in enumerate(lines):
            match = re.search(pattern, line)
            if match:
                variable_name = match.group(1)
                
                # 检查是否在白名单中（技术参数）
                if any(white in variable_name for white in whitelist):
                    continue
                
                # 排除注释行
                if line.strip().startswith('#'):
                    continue
                
                # 检查是否是业务相关的判断
                business_keywords = ['packet_loss', 'status', 'score', 'rate', 'count']
                if any(keyword in variable_name.lower() for keyword in business_keywords):
                    violations.append(HardcodeViolation(
                        file_path=str(file_path),
                        line_number=i + 1,
                        violation_type="判断规则硬编码",
                        description=self.violation_patterns["判断规则硬编码"]["description"],
                        code_snippet=line.strip()
                    ))
        
        return violations
    
    def _check_parameter_mapping(
        self,
        file_path: Path,
        lines: List[str]
    ) -> List[HardcodeViolation]:
        """检查参数映射硬编码"""
        violations = []
        pattern = self.violation_patterns["参数映射硬编码"]["pattern"]
        
        for i, line in enumerate(lines):
            if re.search(pattern, line):
                # 排除注释行和文档字符串
                if line.strip().startswith('#') or '"""' in line:
                    continue
                
                violations.append(HardcodeViolation(
                    file_path=str(file_path),
                    line_number=i + 1,
                    violation_type="参数映射硬编码",
                    description=self.violation_patterns["参数映射硬编码"]["description"],
                    code_snippet=line.strip()
                ))
        
        return violations
    
    def _check_default_values(
        self,
        file_path: Path,
        lines: List[str]
    ) -> List[HardcodeViolation]:
        """检查默认值硬编码"""
        violations = []
        pattern = self.violation_patterns["默认值硬编码"]["pattern"]
        whitelist = self.violation_patterns["默认值硬编码"]["whitelist"]
        
        for i, line in enumerate(lines):
            match = re.search(pattern, line)
            if match:
                # 检查是否在白名单中
                if any(white in line for white in whitelist):
                    continue
                
                # 排除注释行
                if line.strip().startswith('#'):
                    continue
                
                violations.append(HardcodeViolation(
                    file_path=str(file_path),
                    line_number=i + 1,
                    violation_type="默认值硬编码",
                    description=self.violation_patterns["默认值硬编码"]["description"],
                    code_snippet=line.strip()
                ))
        
        return violations
    
    def _check_business_text(
        self,
        file_path: Path,
        lines: List[str]
    ) -> List[HardcodeViolation]:
        """检查业务文本硬编码"""
        violations = []
        min_length = self.violation_patterns["业务文本硬编码"]["min_chinese_length"]
        
        for i, line in enumerate(lines):
            # 提取字符串字面量
            string_matches = re.findall(r'["\']([^"\']+)["\']', line)
            
            for text in string_matches:
                # 计算中文字符数量
                chinese_count = len(re.findall(r'[\u4e00-\u9fff]', text))
                
                if chinese_count > min_length:
                    # 排除日志消息（允许）
                    if 'logger.' in line or 'log(' in line:
                        continue
                    
                    violations.append(HardcodeViolation(
                        file_path=str(file_path),
                        line_number=i + 1,
                        violation_type="业务文本硬编码",
                        description=f"{self.violation_patterns['业务文本硬编码']['description']}",
                        code_snippet=line.strip()[:100]
                    ))
        
        return violations
    
    def _check_ast(
        self,
        file_path: Path,
        content: str
    ) -> List[HardcodeViolation]:
        """使用AST进行深度检查"""
        violations = []
        
        try:
            tree = ast.parse(content)
            
            # 检查硬编码的字典定义
            for node in ast.walk(tree):
                if isinstance(node, ast.Dict):
                    # 检查是否是参数映射相关的字典
                    if hasattr(node, 'lineno'):
                        line_content = content.split('\n')[node.lineno - 1]
                        
                        # 检查是否包含业务参数映射
                        if any(keyword in line_content.lower() for keyword in ['mapping', 'params', 'rules']):
                            # 进一步检查字典的键
                            for key in node.keys:
                                if isinstance(key, ast.Constant):
                                    key_value = key.value
                                    if isinstance(key_value, str) and any(
                                        business_key in key_value.lower() 
                                        for business_key in ['domain', 'target', 'url', 'ip']
                                    ):
                                        violations.append(HardcodeViolation(
                                            file_path=str(file_path),
                                            line_number=node.lineno,
                                            violation_type="AST检测:参数映射硬编码",
                                            description="检测到业务参数映射字典，应从映射文档读取",
                                            code_snippet=line_content.strip()
                                        ))
                                        break
        
        except SyntaxError:
            # 语法错误，跳过AST检查
            pass
        
        return violations
    
    def check_directory(self, directory: Path) -> None:
        """检查目录中的所有Python文件"""
        for py_file in directory.rglob('*.py'):
            # 跳过测试文件和迁移文件
            if 'test_' in py_file.name or 'migration' in str(py_file):
                continue
            
            violations = self.check_file(py_file)
            self.violations.extend(violations)
    
    def generate_report(self) -> str:
        """生成合规性检查报告"""
        report_lines = [
            "=" * 80,
            "零硬编码合规性检查报告",
            "=" * 80,
            ""
        ]
        
        if not self.violations:
            report_lines.append("✅ 恭喜！未发现硬编码违规。")
        else:
            report_lines.append(f"❌ 发现 {len(self.violations)} 处硬编码违规\n")
            
            # 按违规类型分组
            violations_by_type = {}
            for violation in self.violations:
                if violation.violation_type not in violations_by_type:
                    violations_by_type[violation.violation_type] = []
                violations_by_type[violation.violation_type].append(violation)
            
            # 输出每种类型的违规
            for vtype, vlist in violations_by_type.items():
                report_lines.append(f"\n{'=' * 80}")
                report_lines.append(f"违规类型: {vtype} ({len(vlist)} 处)")
                report_lines.append('=' * 80)
                
                for violation in vlist:
                    report_lines.append(f"\n文件: {violation.file_path}")
                    report_lines.append(f"行号: {violation.line_number}")
                    report_lines.append(f"描述: {violation.description}")
                    report_lines.append(f"代码: {violation.code_snippet}")
                    report_lines.append("-" * 80)
            
            # 整改建议
            report_lines.append("\n" + "=" * 80)
            report_lines.append("整改建议")
            report_lines.append("=" * 80)
            report_lines.append("1. 将所有诊断步骤定义迁移到知识库文档")
            report_lines.append("2. 将判断规则迁移到映射文档中")
            report_lines.append("3. 删除硬编码的参数映射，改为从映射文档读取")
            report_lines.append("4. 业务相关默认值应定义在配置文档中")
            report_lines.append("5. 长业务文本应存储在知识库中，通过LLM动态生成")
        
        report_lines.append("\n" + "=" * 80)
        
        return "\n".join(report_lines)


def main():
    """主函数"""
    # 获取项目根目录
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    
    print("开始零硬编码合规性检查...")
    print(f"项目根目录: {project_root}\n")
    
    # 创建检查器
    checker = HardcodeComplianceChecker(str(project_root))
    
    # 检查关键目录
    agents_dir = project_root / "backend" / "agents"
    services_dir = project_root / "backend" / "app" / "services"
    
    if agents_dir.exists():
        print(f"检查目录: {agents_dir}")
        checker.check_directory(agents_dir)
    
    if services_dir.exists():
        print(f"检查目录: {services_dir}")
        checker.check_directory(services_dir)
    
    # 生成报告
    report = checker.generate_report()
    print("\n" + report)
    
    # 保存报告到文件
    report_file = project_root / "hardcode_compliance_report.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n报告已保存到: {report_file}")
    
    # 返回退出码
    return 0 if len(checker.violations) == 0 else 1


if __name__ == "__main__":
    exit(main())
