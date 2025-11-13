#!/bin/bash

# BeeSearch本地部署脚本
# 用于本地环境的服务部署和管理

set -e  # 遇到错误立即退出

# 默认配置
SERVICE_NAME="beeSearch"
CONFIG_FILE="config.json"
LOG_DIR="./logs"
PYTHON_CMD="python3"
VENV_DIR="venv"
SERVICE_PORT="8201"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印带颜色的信息
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 显示帮助信息
show_help() {
    cat << EOF
BeeSearch 本地部署脚本

用法: $0 [命令]

命令:
    install     安装依赖
    start       启动服务
    stop        停止服务
    restart     重启服务
    status      查看服务状态
    logs        查看服务日志
    test        测试服务
    clean       清理日志和缓存
    --help      显示此帮助信息

示例:
    $0 install    # 安装依赖
    $0 start      # 启动服务
    $0 status     # 查看状态
    $0 test       # 测试服务

EOF
}

# 检查本地环境
check_local_env() {
    print_info "检查本地环境..."
    
    # 检查Python
    if ! command -v $PYTHON_CMD &> /dev/null; then
        print_error "未安装 $PYTHON_CMD"
        exit 1
    fi
    
    # 检查必需文件
    if [[ ! -f "$CONFIG_FILE" ]]; then
        print_error "配置文件不存在: $CONFIG_FILE"
        exit 1
    fi
    
    if [[ ! -f "requirements.txt" ]]; then
        print_error "requirements.txt 文件不存在"
        exit 1
    fi
    
    if [[ ! -f "main.py" ]]; then
        print_error "main.py 文件不存在"
        exit 1
    fi
    
    # 检查app目录
    if [[ ! -d "app" ]]; then
        print_error "app 目录不存在"
        exit 1
    fi
    
    print_success "本地环境检查通过"
}

# 安装依赖
install_dependencies() {
    print_info "安装Python依赖..."
    
    # 创建虚拟环境（如果不存在）
    if [[ ! -d "$VENV_DIR" ]]; then
        print_info "创建Python虚拟环境..."
        $PYTHON_CMD -m venv $VENV_DIR
    fi
    
    # 激活虚拟环境并安装依赖
    print_info "安装依赖包..."
    source $VENV_DIR/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt --break-system-packages 2>/dev/null || pip install -r requirements.txt
    
    print_success "依赖安装完成"
}

# 启动服务
start_service() {
    print_info "启动服务..."
    
    # 检查是否已在运行
    if pgrep -f "python.*main.py" > /dev/null; then
        print_warning "服务已在运行"
        return 0
    fi
    
    # 创建日志目录
    mkdir -p $LOG_DIR
    
    # 激活虚拟环境并启动服务
    source $VENV_DIR/bin/activate
    nohup $PYTHON_CMD main.py > $LOG_DIR/service.log 2>&1 &
    
    # 等待服务启动
    sleep 3
    
    if pgrep -f "python.*main.py" > /dev/null; then
        print_success "服务启动成功"
        print_info "服务地址: http://localhost:$SERVICE_PORT"
        print_info "API文档: http://localhost:$SERVICE_PORT/docs"
    else
        print_error "服务启动失败"
        print_info "查看日志: tail -n 50 $LOG_DIR/service.log"
        exit 1
    fi
}

# 停止服务
stop_service() {
    print_info "停止服务..."
    
    # 查找并停止进程
    pkill -f "python.*main.py" || true
    
    # 确保进程已停止
    sleep 2
    if pgrep -f "python.*main.py" > /dev/null; then
        print_warning "仍有进程在运行，强制终止..."
        pkill -9 -f "python.*main.py" || true
    fi
    
    print_success "服务已停止"
}

# 查看服务状态
show_status() {
    print_info "服务状态:"
    
    if pgrep -f "python.*main.py" > /dev/null; then
        local pid=$(pgrep -f "python.*main.py" | head -n1)
        print_success "服务正在运行 (PID: $pid)"
        print_info "服务地址: http://localhost:$SERVICE_PORT"
        
        # 检查端口监听
        if command -v lsof &> /dev/null; then
            if lsof -i :$SERVICE_PORT &> /dev/null; then
                print_success "端口 $SERVICE_PORT 正在监听"
            else
                print_warning "端口 $SERVICE_PORT 未监听"
            fi
        fi
    else
        print_warning "服务未运行"
    fi
}

# 查看日志
show_logs() {
    print_info "服务日志:"
    
    if [[ -f "$LOG_DIR/service.log" ]]; then
        tail -n 50 "$LOG_DIR/service.log"
    else
        print_warning "日志文件不存在"
    fi
}

# 测试服务
test_service() {
    print_info "测试服务..."
    
    # 检查服务是否运行
    if ! pgrep -f "python.*main.py" > /dev/null; then
        print_error "服务未运行，请先启动服务"
        exit 1
    fi
    
    # 测试健康检查
    print_info "测试健康检查..."
    if curl -s "http://localhost:$SERVICE_PORT/health" > /dev/null; then
        print_success "健康检查通过"
    else
        print_error "健康检查失败"
        exit 1
    fi
    
    # 测试API
    print_info "测试API..."
    if curl -s "http://localhost:$SERVICE_PORT/docs" > /dev/null; then
        print_success "API文档可访问"
    else
        print_error "API文档访问失败"
        exit 1
    fi
    
    # 测试搜索功能
    print_info "测试搜索功能..."
    local test_result=$(curl -s -G "http://localhost:$SERVICE_PORT/article_search/search" --data-urlencode "query=测试" 2>/dev/null || echo "")
    if [[ -n "$test_result" ]]; then
        print_success "搜索API正常"
    else
        print_warning "搜索API可能有问题"
    fi
    
    print_success "服务测试完成"
}

# 清理日志和缓存
clean_logs() {
    print_info "清理日志和缓存..."
    
    # 清理日志
    if [[ -d "$LOG_DIR" ]]; then
        rm -f "$LOG_DIR"/*.log
        print_success "日志已清理"
    fi
    
    # 清理Python缓存
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find . -name "*.pyc" -delete 2>/dev/null || true
    
    # 清理whoosh索引（可选）
    if [[ -d "./whoosh_index" ]]; then
        print_info "清理whoosh索引..."
        rm -rf "./whoosh_index"
        print_success "whoosh索引已清理"
    fi
    
    print_success "清理完成"
}

# 重启服务
restart_service() {
    print_info "重启服务..."
    stop_service
    sleep 2
    start_service
}

# 主函数
main() {
    COMMAND=""
    
    if [[ $# -eq 0 ]]; then
        show_help
        exit 0
    fi
    
    COMMAND=$1
    
    case $COMMAND in
        install)
            check_local_env
            install_dependencies
            ;;
        start)
            check_local_env
            start_service
            ;;
        stop)
            stop_service
            ;;
        restart)
            restart_service
            ;;
        status)
            show_status
            ;;
        logs)
            show_logs
            ;;
        test)
            test_service
            ;;
        clean)
            clean_logs
            ;;
        --help)
            show_help
            ;;
        *)
            print_error "未知命令: $COMMAND"
            show_help
            exit 1
            ;;
    esac
}

# 如果脚本被直接执行
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi