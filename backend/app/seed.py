from sqlalchemy.orm import Session

from app.models.kb_article import KbArticle

KB_ARTICLES = [
    {
        "article_id": "KB-PRINTER-001",
        "device_type": "printer",
        "issue_category": "paper_jam",
        "title": "打印机卡纸处理",
        "content": "适用于常见办公打印机卡纸。",
        "keywords": ["卡纸", "纸", "打印", "堵", "jam"],
        "solution_steps": [
            "关闭打印机电源并打开前盖。",
            "沿出纸方向缓慢取出卡住的纸张，确认没有碎纸残留。",
            "重新放置纸盒，重启打印机并打印测试页。",
        ],
    },
    {
        "article_id": "KB-PRINTER-002",
        "device_type": "printer",
        "issue_category": "offline",
        "title": "打印机离线处理",
        "content": "适用于打印机无法连接或显示离线。",
        "keywords": ["离线", "无法打印", "连接", "网络"],
        "solution_steps": [
            "确认打印机电源和网线连接正常。",
            "在电脑打印队列中取消暂停打印或脱机使用打印机。",
            "重启打印机后重新发送测试打印任务。",
        ],
    },
    {
        "article_id": "KB-PROJECTOR-001",
        "device_type": "projector",
        "issue_category": "no_display",
        "title": "投影仪无画面处理",
        "content": "适用于会议室投影仪有电但没有画面。",
        "keywords": ["没有画面", "无画面", "黑屏", "HDMI", "投影"],
        "solution_steps": [
            "确认电脑已连接正确的 HDMI 或无线投屏输入源。",
            "使用投影仪遥控器切换到对应输入源。",
            "重启投影仪和电脑投屏功能后再次尝试。",
        ],
    },
    {
        "article_id": "KB-ACCESS-001",
        "device_type": "access_control",
        "issue_category": "card_no_response",
        "title": "门禁刷卡无反应处理",
        "content": "适用于门禁读卡器刷卡后无声音或无响应。",
        "keywords": ["刷卡", "没反应", "无反应", "门禁", "进不来"],
        "solution_steps": [
            "确认读卡器电源指示灯是否亮起。",
            "换一张已确认有效的门禁卡测试。",
            "如多张卡均无响应，请联系维修人员检查读卡器线路。",
        ],
    },
    {
        "article_id": "KB-SCANNER-001",
        "device_type": "scanner",
        "issue_category": "network_failure",
        "title": "扫码枪无法联网处理",
        "content": "适用于仓库扫码枪无法连接无线网络。",
        "keywords": ["联网", "网络", "扫码枪", "仓库", "wifi", "无线"],
        "solution_steps": [
            "确认扫码枪处于公司无线网络覆盖范围内。",
            "重启扫码枪并重新连接指定 Wi-Fi。",
            "如仍无法连接，请记录设备编号后创建维修工单。",
        ],
    },
]


def seed_kb_articles(db: Session) -> None:
    for item in KB_ARTICLES:
        exists = db.query(KbArticle).filter(KbArticle.article_id == item["article_id"]).first()
        if not exists:
            db.add(KbArticle(**item))
    db.commit()
