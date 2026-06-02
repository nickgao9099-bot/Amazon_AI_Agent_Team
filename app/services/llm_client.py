"""
LLM 客户端服务模块
支持 OpenAI-compatible API 接口，可接入多种模型
"""

import os
import json
import re
import ssl
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

from dotenv import load_dotenv

# 启动时加载 .env 文件，使 os.getenv("OPENAI_API_KEY") 生效
_ENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), ".env")
load_dotenv(_ENV_PATH)


class LLMClient:
    """LLM 客户端，支持 OpenAI-compatible API"""

    def __init__(
        self,
        api_key: str = None,
        api_base: str = None,
        model: str = "gpt-4o-mini",
        verify_ssl: bool = True,
    ):
        """
        初始化 LLM 客户端

        Args:
            api_key: API Key，优先参数，其次环境变量 OPENAI_API_KEY
            api_base: API 端点，默认 https://api.openai.com/v1，支持自定义
            model: 模型名称
            verify_ssl: 是否验证 SSL 证书，部分私有部署需关闭
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.api_base = (api_base or "https://api.openai.com/v1").rstrip("/")
        self.model = model
        self.verify_ssl = verify_ssl
        self._enabled = bool(self.api_key)

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool):
        self._enabled = value and bool(self.api_key)

    def is_enabled(self) -> bool:
        return self._enabled

    def configure(
        self,
        api_key: str = None,
        api_base: str = None,
        model: str = None,
        verify_ssl: bool = None,
    ):
        """运行时更新配置"""
        if api_key:
            self.api_key = api_key
            self._enabled = True
        if api_base:
            self.api_base = api_base.rstrip("/")
        if model:
            self.model = model
        if verify_ssl is not None:
            self.verify_ssl = verify_ssl

    # ==================== 核心 API 调用 ====================

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        response_format: Dict[str, str] = None,
    ) -> Tuple[bool, Optional[str], str]:
        """
        调用 OpenAI-compatible Chat Completion API

        Returns:
            (success, content, error_message)
        """
        if not self._enabled:
            return False, None, "LLM 未启用，请配置 API Key"

        url = f"{self.api_base}/chat/completions"

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format:
            payload["response_format"] = response_format

        try:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            req = Request(url, data=data, method="POST")
            req.add_header("Content-Type", "application/json")
            req.add_header("Authorization", f"Bearer {self.api_key}")

            ctx = _get_ssl_context(self.verify_ssl)
            with urlopen(req, timeout=120, context=ctx) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                content = result["choices"][0]["message"]["content"]
                return True, content.strip(), ""

        except HTTPError as e:
            error_body = ""
            try:
                error_body = e.read().decode("utf-8")[:500]
            except Exception:
                pass
            return False, None, f"API 请求失败 (HTTP {e.code}): {error_body}"

        except URLError as e:
            return False, None, f"网络连接失败: {str(e.reason)}"

        except Exception as e:
            return False, None, f"调用失败: {str(e)}"

    # ==================== 广告深度诊断 ====================

    def diagnose_ads(
        self,
        context: Dict[str, Any],
        temperature: float = 0.5,
    ) -> Tuple[bool, Optional[Dict[str, Any]], str]:
        """
        广告 AI 深度诊断

        Args:
            context: 由 ads_ai_context_builder 构建的压缩上下文
            temperature: 创造性温度（建议 0.5，保持策略稳定性）

        Returns:
            (success, parsed_json_dict, error_message)
        """
        # 1. 读取系统提示词
        system_prompt = self._load_diagnosis_prompt()

        # 2. 构建用户消息
        user_message = json.dumps(context, indent=2, ensure_ascii=False)

        messages = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": f"请基于以下广告分析数据，进行深度诊断并输出严格 JSON：\n\n{user_message}",
            },
        ]

        # 3. 调用 LLM
        success, content, error = self.chat_completion(
            messages=messages,
            temperature=temperature,
            max_tokens=3000,
        )

        if not success:
            return False, None, error

        # 4. 解析 JSON
        return self._parse_diagnosis_json(content, content)

    def _load_diagnosis_prompt(self) -> str:
        """加载诊断提示词"""
        prompt_paths = [
            os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
                os.path.abspath(__file__)))), "prompts", "ads_deep_diagnosis_prompt.md"),
            os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "prompts", "ads_deep_diagnosis_prompt.md"),
        ]
        for path in prompt_paths:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    return f.read()
        # 兜底
        return "你是资深 Amazon Ads 广告优化专家。请基于输入数据进行深度诊断，输出严格 JSON。"

    def _parse_diagnosis_json(
        self,
        raw_content: str,
        fallback_content: str,
    ) -> Tuple[bool, Optional[Dict[str, Any]], str]:
        """
        解析 AI 返回的 JSON

        处理各种异常情况：
        - Markdown 代码块包裹
        - 首尾多余文本
        - JSON 解析失败重试
        """
        content = raw_content.strip()

        # 尝试提取 ```json ... ``` 代码块
        if "```json" in content:
            match = re.search(r"```json\s*\n?(.*?)\n?\s*```", content, re.DOTALL)
            if match:
                content = match.group(1).strip()
        elif "```" in content:
            match = re.search(r"```\s*\n?(.*?)\n?\s*```", content, re.DOTALL)
            if match:
                content = match.group(1).strip()

        # 尝试找到第一个 { 和最后一个 }
        first_brace = content.find("{")
        last_brace = content.rfind("}")
        if first_brace != -1 and last_brace != -1:
            content = content[first_brace : last_brace + 1]

        # 解析 JSON
        try:
            result = json.loads(content)
            return True, result, ""
        except json.JSONDecodeError as e:
            # 尝试基础清理后重试
            try:
                cleaned = content.replace("\n", " ").replace("\r", " ")
                result = json.loads(cleaned)
                return True, result, ""
            except json.JSONDecodeError:
                pass

            return (
                False,
                {"raw_response": raw_content},
                f"AI 返回无法解析为 JSON: {str(e)}",
            )

    # ==================== 模板回退（无 API Key 时） ====================

    def diagnose_ads_template(
        self,
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        无 AI 时的模板诊断（规则回退）
        """
        summary = context.get("account_summary", {})
        acos = summary.get("acos", 0)
        target_acos = context.get("business_context", {}).get("target_acos", 25)
        findings = context.get("rule_findings", {})
        waste_count = len(findings.get("waste_terms", []))
        high_acos_count = len(findings.get("high_acos_terms", []))
        potential_count = len(findings.get("potential_terms", []))

        # 健康分计算
        if acos <= target_acos:
            health_score = 80
            status = "盈利期"
        elif acos <= target_acos * 1.5:
            health_score = 60
            status = "防守期"
        elif acos <= target_acos * 2:
            health_score = 40
            status = "危险期"
        else:
            health_score = 20
            status = "危险期"

        # 减分
        health_score -= min(waste_count * 5, 20)
        health_score -= min(high_acos_count * 3, 15)
        health_score = max(health_score, 0)

        return {
            "summary": f"当前 ACoS {acos:.1f}%，目标 {target_acos}%（模板诊断，非 AI 分析）",
            "overall_judgement": {
                "health_score": health_score,
                "status": status,
                "main_issue": f"发现 {waste_count} 个烧钱词，{high_acos_count} 个高 ACoS 词" if waste_count or high_acos_count else "未发现严重问题",
            },
            "key_findings": [],
            "actions": [],
            "do_not_touch": [],
            "watchlist": [],
            "boss_brief": f"当前 ACoS {acos:.1f}%（目标 {target_acos}%），" +
                          f"发现 {waste_count} 个烧钱词和 {high_acos_count} 个高 ACoS 词，" +
                          f"{potential_count} 个潜力词。建议优先处理 P0 问题。" if waste_count or high_acos_count else f"当前 ACoS {acos:.1f}%，运营正常。",
            "_template_mode": True,
        }

    # ==================== 老板简报（保留原有方法兼容） ====================

    def generate_briefing(
        self,
        ads_summary: Dict[str, Any],
        profit_summary: Dict[str, Any],
        recommendations: List[Dict[str, Any]],
    ) -> str:
        """生成老板简报（保留原有兼容性）"""
        if not self._enabled:
            return self._generate_briefing_template(ads_summary, profit_summary, recommendations)

        # AI 模式
        prompt = self._build_briefing_prompt(ads_summary, profit_summary, recommendations)
        success, content, _ = self.chat_completion(
            messages=[
                {"role": "system", "content": "你是一位经验丰富的 Amazon 运营总监，生成每日运营简报。"},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
        )
        if success and content:
            return content
        return self._generate_briefing_template(ads_summary, profit_summary, recommendations)

    def _generate_briefing_template(self, ads_summary, profit_summary, recommendations) -> str:
        """模板简报（保留原有逻辑）"""
        today = datetime.now().strftime("%Y-%m-%d")
        total_spend = ads_summary.get("total_spend", 0)
        total_sales = ads_summary.get("total_sales", 0)
        overall_acos = ads_summary.get("overall_acos", 0)
        p0_recs = [r for r in recommendations if r.get("priority") == "P0"]
        p1_recs = [r for r in recommendations if r.get("priority") == "P1"]
        pending = len([r for r in recommendations if r.get("needs_confirmation")])

        report = f"""# 今日 Amazon AI 运营简报

**日期**: {today} | **生成时间**: {datetime.now().strftime('%H:%M')}

## 今日概况
| 指标 | 数值 |
|------|------|
| 总广告花费 | ${total_spend:,.2f} |
| 总销售额 | ${total_sales:,.2f} |
| 整体 ACoS | {overall_acos:.1f}% |
| P0 问题 | {len(p0_recs)} 个 |
| 待审批 | {pending} 项 |

## 最重要的 3 个问题
"""
        for i, rec in enumerate(p0_recs[:3], 1):
            report += f"\n{i}. **{rec.get('object_name', 'N/A')}**: {rec.get('issue', '')}\n"

        report += f"\n*此报告由 Amazon AI Agent Team 自动生成*"
        return report

    def _build_briefing_prompt(self, ads_summary, profit_summary, recommendations) -> str:
        return f"""作为 Amazon 运营总监，请生成每日运营简报：

【广告数据】
{json.dumps(ads_summary, indent=2, ensure_ascii=False)}

【利润数据】
{json.dumps(profit_summary, indent=2, ensure_ascii=False)}

【建议列表】
{json.dumps(recommendations, indent=2, ensure_ascii=False)}

要求：简洁明了，突出最重要的信息。"""

    def summarize_findings(self, data: List[Dict[str, Any]]) -> str:
        """汇总发现"""
        if not self._enabled:
            return f"共发现 {len(data)} 项数据"
        return f"共发现 {len(data)} 项数据"

    # ==================== 独立函数式 API（新增） ====================

    def diagnose_ads_from_context(
        self,
        ads_ai_context: Dict[str, Any],
        temperature: float = 0.2,
        max_tokens: int = 4000,
    ) -> Tuple[bool, Optional[Dict[str, Any]], str]:
        """
        基于预构建的 ads_ai_context 进行 AI 深度诊断（新版接口）

        Args:
            ads_ai_context: 由 ads_ai_context_builder 生成的压缩上下文
            temperature: 温度
            max_tokens: 最大 token

        Returns:
            (success, parsed_dict, error_message)
        """
        system_prompt = self._load_diagnosis_prompt()
        user_message = json.dumps(ads_ai_context, indent=2, ensure_ascii=False)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"请基于以下广告分析数据，进行深度诊断并输出严格 JSON：\n\n{user_message}"},
        ]

        success, content, error = self.chat_completion(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        if not success:
            return False, None, error

        return self._parse_diagnosis_json(content, content)


# ==================== 全局工具函数 ====================


def call_llm_json(
    messages: list,
    model: str,
    api_base_url: str,
    api_key: str,
    temperature: float = 0.2,
    max_tokens: int = 4000,
    verify_ssl: bool = True,
) -> dict:
    """
    独立函数：调用 OpenAI-compatible API 并返回解析后的 JSON dict

    Args:
        messages: OpenAI 格式的消息列表 [{"role": "system", "content": "..."}, ...]
        model: 模型名称
        api_base_url: API 端点，如 https://api.openai.com/v1
        api_key: API Key
        temperature: 温度
        max_tokens: 最大 token

    Returns:
        解析后的 dict，含 _success / _error / raw_response 等字段
    """
    result = {"_success": False, "_error": "", "raw_response": ""}

    if not api_key:
        result["_error"] = "未配置 API Key"
        return result

    url = f"{api_base_url.rstrip('/')}/chat/completions"

    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    try:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = Request(url, data=data, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", f"Bearer {api_key}")

        ctx = _get_ssl_context(verify_ssl)
        with urlopen(req, timeout=120, context=ctx) as resp:
            resp_data = json.loads(resp.read().decode("utf-8"))
            content = resp_data["choices"][0]["message"]["content"].strip()

    except HTTPError as e:
        try:
            err = e.read().decode("utf-8")[:500]
        except Exception:
            err = str(e)
        result["_error"] = f"API 请求失败 (HTTP {e.code}): {err}"
        result["raw_response"] = err
        return result
    except URLError as e:
        result["_error"] = f"网络连接失败: {str(e.reason)}"
        return result
    except Exception as e:
        result["_error"] = f"调用失败: {str(e)}"
        return result

    result["raw_response"] = content

    # ---- JSON 解析 ----
    parsed = _parse_json_safe(content)
    if parsed is not None:
        for k, v in parsed.items():
            result[k] = v
        result["_success"] = True
    else:
        result["_success"] = False
        result["_error"] = "AI 返回内容不是合法 JSON，请检查模型输出或降低 temperature"

    return result


def _get_ssl_context(verify: bool) -> ssl.SSLContext:
    """获取 SSL 上下文，verify=False 时跳过证书验证"""
    if verify:
        return ssl.create_default_context()
    return ssl._create_unverified_context()


def _parse_json_safe(raw: str):
    """安全解析 JSON，处理 Markdown 代码块包裹等"""
    content = raw.strip()

    # 提取 ```json ... ``` 或 ``` ... ```
    if "```" in content:
        m = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", content, re.DOTALL)
        if m:
            content = m.group(1).strip()

    # 截取 { ... }
    first = content.find("{")
    last = content.rfind("}")
    if first != -1 and last != -1:
        content = content[first : last + 1]

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        try:
            return json.loads(content.replace("\n", " ").replace("\r", " "))
        except json.JSONDecodeError:
            return None


def load_ai_settings() -> dict:
    """加载 AI 配置，优先从环境变量读取 API Key"""
    config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), "config", "ai_settings.json")
    settings = {}
    try:
        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                settings = json.load(f)
    except Exception:
        pass

    # 优先使用环境变量中的 API Key
    env_api_key = os.getenv("OPENAI_API_KEY")
    if env_api_key:
        settings["api_key"] = env_api_key

    return settings


# 全局实例
_llm_client_instance: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """获取 LLM 客户端实例"""
    global _llm_client_instance
    if _llm_client_instance is None:
        _llm_client_instance = LLMClient()
    return _llm_client_instance
