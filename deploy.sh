#!/bin/bash

# BeeSearch部署脚本
# 支持SSH上传、配置管理和服务启动

set -e  # 遇到错误立即退出

# 默认配置
REMOTE_HOST=""
REMOTE_USER=""
REMOTE_DIR="/opt/beeSearch"
SERVICE_NAME="beeSearch"
CONFIG_FILE="config.json"
BACKUP_DIR="/opt/backups/beeSearch"
LOG_DIR="/var/log/beeSearch"
PYTHON_CMD="python3"
VENV_DIR="venv"
SERVICE_PORT="8201"

# 预设配置 - 方便快速使用
# 使用方式: ./deploy.sh status @lighthouse
# 使用普通数组，格式: preset_name|config_args
PRESET_CONFIGS=(
    "lighthouse|-h 118.25.178.235 -u lighthouse -d /home/lighthouse/beeSearch"
    "local|-h localhost -u $USER -d $HOME/beeSearch"
)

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
BeeSearch 部署脚本

用法: $0 [选项] [命令]

命令:
    deploy      完整部署流程 (上传文件 -> 安装依赖 -> 启动服务)
    upload      仅上传文件
    install     仅安装依赖
    start       启动服务
    stop        停止服务
    restart     重启服务
    status      查看服务状态
    logs        查看服务日志
    backup      备份当前部署
    rollback    回滚到上一个版本
    config      更新配置文件

预设配置:
    @lighthouse     使用 lighthouse 服务器配置
    @local         使用本地服务器配置

选项:
    -h, --host HOST         远程主机地址
    -u, --user USER         远程用户名
    -d, --dir DIR           远程部署目录 (默认: $REMOTE_DIR)
    -c, --config FILE       本地配置文件路径 (默认: $CONFIG_FILE)
    -s, --service NAME      服务名称 (默认: $SERVICE_NAME)
    -k, --key FILE          SSH私钥文件路径
    -p, --port PORT         SSH端口 (默认: 22)
    -v, --venv DIR          Python虚拟环境目录名 (默认: $VENV_DIR)
    --help                  显示此帮助信息

示例:
    # 使用预设配置
    $0 status @lighthouse
    $0 deploy @lighthouse
    $0 logs @local
    
    # 手动指定参数
    $0 deploy -h 192.168.1.100 -u ubuntu
    $0 upload -h example.com -u deploy -c production.json
    $0 start -h server.com -u admin
    $0 logs -h server.com -u admin

EOF
}

# 解析命令行参数
parse_args() {
    COMMAND=""
    SSH_KEY=""
    SSH_PORT=22
    
    # 首先处理预设配置
    local args=()
    local found_preset=false
    
    for arg in "$@"; do
        if [[ "$arg" == @* ]]; then
            local preset_name="${arg#@}"
            
            # 查找预设配置
            local preset_found=false
            local preset_config=""
            
            for preset in "${PRESET_CONFIGS[@]}"; do
                local name="${preset%%|*}"
                local config="${preset#*|}"
                if [[ "$name" == "$preset_name" ]]; then
                    preset_config="$config"
                    preset_found=true
                    break
                fi
            done
            
            if [[ "$preset_found" == true ]]; then
                print_info "使用预设配置: $preset_name"
                # 解析预设配置参数
                eval "args+=( $preset_config )"
                found_preset=true
            else
                print_error "未知的预设配置: $preset_name"
                echo "可用预设:"
                for preset in "${PRESET_CONFIGS[@]}"; do
                    echo "  - ${preset%%|*}"
                done
                exit 1
            fi
        else
            args+=("$arg")
        fi
    done
    
    # 如果没有找到预设配置，使用原始参数
    if [[ "$found_preset" == false ]]; then
        args=("$@")
    fi
    

    
    # 解析处理后的参数
    local i=0
    while [[ $i -lt ${#args[@]} ]]; do
        local arg="${args[$i]}"
        case $arg in
            deploy|upload|install|start|stop|restart|status|logs|backup|rollback|config)
                COMMAND=$arg
                ((i++))
                ;;
            -h|--host)
                if [[ $((i+1)) -lt ${#args[@]} ]]; then
                    REMOTE_HOST="${args[$((i+1))]}"
                    ((i+=2))
                else
                    print_error "缺少主机参数"
                    exit 1
                fi
                ;;
            -u|--user)
                if [[ $((i+1)) -lt ${#args[@]} ]]; then
                    REMOTE_USER="${args[$((i+1))]}"
                    ((i+=2))
                else
                    print_error "缺少用户参数"
                    exit 1
                fi
                ;;
            -d|--dir)
                if [[ $((i+1)) -lt ${#args[@]} ]]; then
                    REMOTE_DIR="${args[$((i+1))]}"
                    ((i+=2))
                else
                    print_error "缺少目录参数"
                    exit 1
                fi
                ;;
            -c|--config)
                if [[ $((i+1)) -lt ${#args[@]} ]]; then
                    CONFIG_FILE="${args[$((i+1))]}"
                    ((i+=2))
                else
                    print_error "缺少配置文件参数"
                    exit 1
                fi
                ;;
            -s|--service)
                if [[ $((i+1)) -lt ${#args[@]} ]]; then
                    SERVICE_NAME="${args[$((i+1))]}"
                    ((i+=2))
                else
                    print_error "缺少服务名称参数"
                    exit 1
                fi
                ;;
            -k|--key)
                if [[ $((i+1)) -lt ${#args[@]} ]]; then
                    SSH_KEY="${args[$((i+1))]}"
                    ((i+=2))
                else
                    print_error "缺少SSH密钥参数"
                    exit 1
                fi
                ;;
            -p|--port)
                if [[ $((i+1)) -lt ${#args[@]} ]]; then
                    SSH_PORT="${args[$((i+1))]}"
                    ((i+=2))
                else
                    print_error "缺少端口参数"
                    exit 1
                fi
                ;;
            -v|--venv)
                if [[ $((i+1)) -lt ${#args[@]} ]]; then
                    VENV_DIR="${args[$((i+1))]}"
                    ((i+=2))
                else
                    print_error "缺少虚拟环境目录参数"
                    exit 1
                fi
                ;;
            --help)
                show_help
                exit 0
                ;;
            *)
                print_error "未知参数: $arg"
                show_help
                exit 1
                ;;
        esac
    done
    
    # 验证必需参数
    if [[ -z "$COMMAND" ]]; then
        print_error "请指定命令"
        show_help
        exit 1
    fi
    
    # 需要SSH连接的命令需要验证主机和用户名
    if [[ "$COMMAND" =~ ^(deploy|upload|install|start|stop|restart|status|logs|backup|rollback|config)$ ]]; then
        if [[ -z "$REMOTE_HOST" || -z "$REMOTE_USER" ]]; then
            print_error "命令 '$COMMAND' 需要指定远程主机和用户名"
            echo "请使用 -h 和 -u 参数指定主机和用户名"
            exit 1
        fi
    fi
}

# 构建SSH命令
build_ssh_cmd() {
    local cmd="ssh"
    if [[ -n "$SSH_KEY" ]]; then
        cmd="$cmd -i $SSH_KEY"
    fi
    if [[ "$SSH_PORT" != "22" ]]; then
        cmd="$cmd -p $SSH_PORT"
    fi
    cmd="$cmd $REMOTE_USER@$REMOTE_HOST"
    echo "$cmd"
}

# 构建SCP命令
build_scp_cmd() {
    local cmd="scp"
    if [[ -n "$SSH_KEY" ]]; then
        cmd="$cmd -i $SSH_KEY"
    fi
    if [[ "$SSH_PORT" != "22" ]]; then
        cmd="$cmd -P $SSH_PORT"
    fi
    echo "$cmd"
}

# 检查本地环境
check_local_env() {
    print_info "检查本地环境..."
    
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

# 检查远程环境
check_remote_env() {
    print_info "检查远程环境..."
    
    local ssh_cmd=$(build_ssh_cmd)
    
    # 检查连接
    if ! $ssh_cmd "echo '连接测试'" >/dev/null 2>&1; then
        print_error "无法连接到远程主机 $REMOTE_HOST"
        exit 1
    fi
    
    # 检查Python
    if ! $ssh_cmd "command -v $PYTHON_CMD" >/dev/null 2>&1; then
        print_error "远程主机未安装 $PYTHON_CMD"
        exit 1
    fi
    
    # 检查pip
    if ! $ssh_cmd "command -v pip3" >/dev/null 2>&1 && ! $ssh_cmd "command -v pip" >/dev/null 2>&1; then
        print_warning "远程主机未安装 pip，将尝试安装..."
        $ssh_cmd "sudo apt-get update && sudo apt-get install -y python3-pip || sudo yum install -y python3-pip || true"
    fi
    
    # 创建必要目录
    $ssh_cmd "sudo mkdir -p $REMOTE_DIR $BACKUP_DIR $LOG_DIR && sudo chown $REMOTE_USER:$REMOTE_USER $REMOTE_DIR $BACKUP_DIR $LOG_DIR" >/dev/null 2>&1 || true
    
    print_success "远程环境检查通过"
}

# 上传文件
upload_files() {
    print_info "上传文件到远程主机..."
    
    local ssh_cmd=$(build_ssh_cmd)
    local scp_cmd=$(build_scp_cmd)
    
    # 创建远程临时目录
    local temp_dir="$REMOTE_DIR/tmp_$(date +%s)"
    $ssh_cmd "mkdir -p $temp_dir"
    
    # 上传文件和目录
    print_info "上传应用文件..."
    $scp_cmd -r app "$REMOTE_USER@$REMOTE_HOST:$temp_dir/" >/dev/null
    $scp_cmd main.py "$REMOTE_USER@$REMOTE_HOST:$temp_dir/" >/dev/null
    $scp_cmd requirements.txt "$REMOTE_USER@$REMOTE_HOST:$temp_dir/" >/dev/null
    $scp_cmd config.json "$REMOTE_USER@$REMOTE_HOST:$temp_dir/" >/dev/null
    
    # 排除上传索引目录和其他无用文件
    print_info "排除索引目录和其他无用文件..."
    $ssh_cmd "
        # 删除索引目录（如果存在）
        rm -rf $temp_dir/indexdir 2>/dev/null || true
        rm -rf $temp_dir/whoosh_index 2>/dev/null || true
        rm -rf $temp_dir/data 2>/dev/null || true
        rm -rf $temp_dir/__pycache__ 2>/dev/null || true
        rm -rf $temp_dir/app/__pycache__ 2>/dev/null || true
        rm -rf $temp_dir/app/service/__pycache__ 2>/dev/null || true
        rm -rf $temp_dir/app/api/__pycache__ 2>/dev/null || true
        rm -rf $temp_dir/app/utils/__pycache__ 2>/dev/null || true
        rm -f $temp_dir/*.pyc 2>/dev/null || true
        rm -f $temp_dir/app/*.pyc 2>/dev/null || true
        rm -f $temp_dir/app/service/*.pyc 2>/dev/null || true
        rm -f $temp_dir/deploy_local.sh 2>/dev/null || true
        rm -rf $temp_dir/client 2>/dev/null || true
        rm -rf $temp_dir/logs 2>/dev/null || true
        rm -rf $temp_dir/venv 2>/dev/null || true
    " >/dev/null 2>&1 || true
    
    # 上传系统文件
    if [[ -f "beeSearch.service" ]]; then
        print_info "上传系统服务文件..."
        $scp_cmd beeSearch.service "$REMOTE_USER@$REMOTE_HOST:$temp_dir/" >/dev/null
    fi
    
    if [[ -f "deploy.sh" ]]; then
        print_info "上传部署脚本..."
        $scp_cmd deploy.sh "$REMOTE_USER@$REMOTE_HOST:$temp_dir/" >/dev/null
    fi
    
    # 备份当前版本
    print_info "备份当前版本..."
    $ssh_cmd "if [[ -d $REMOTE_DIR/app ]]; then
        backup_name=\"backup_$(date +%Y%m%d_%H%M%S)\"
        cp -r $REMOTE_DIR $BACKUP_DIR/\$backup_name
        echo \"已备份到: $BACKUP_DIR/\$backup_name\"
    fi" >/dev/null 2>&1 || true
    
    # 替换文件
    print_info "替换文件..."
    $ssh_cmd "
        # 清理旧的应用文件，但保留索引目录
        rm -rf $REMOTE_DIR/app $REMOTE_DIR/main.py $REMOTE_DIR/requirements.txt $REMOTE_DIR/config.json
        
        # 移动新文件
        mv $temp_dir/app $REMOTE_DIR/
        mv $temp_dir/main.py $REMOTE_DIR/
        mv $temp_dir/requirements.txt $REMOTE_DIR/
        mv $temp_dir/config.json $REMOTE_DIR/
        
        # 移动系统服务文件
        if [[ -f $temp_dir/beeSearch.service ]]; then
            sudo mv $temp_dir/beeSearch.service /etc/systemd/system/
        fi
        
        # 清理临时目录
        rm -rf $temp_dir
    "
    
    print_success "文件上传完成"
}

# 安装依赖
install_dependencies() {
    print_info "安装Python依赖..."
    
    local ssh_cmd=$(build_ssh_cmd)
    
    # 进入部署目录
    $ssh_cmd "cd $REMOTE_DIR"
    
    # 创建虚拟环境（如果不存在）
    print_info "创建Python虚拟环境..."
    $ssh_cmd "
        cd $REMOTE_DIR
        if [[ ! -d $VENV_DIR ]]; then
            $PYTHON_CMD -m venv $VENV_DIR
        fi
    "
    
    # 激活虚拟环境并安装依赖
    print_info "安装依赖包..."
    $ssh_cmd "
        cd $REMOTE_DIR
        source $VENV_DIR/bin/activate
        pip install --upgrade pip
        pip install -r requirements.txt --break-system-packages || pip install -r requirements.txt
    "
    
    print_success "依赖安装完成"
}

# 创建系统服务
create_system_service() {
    print_info "创建系统服务..."
    
    local ssh_cmd=$(build_ssh_cmd)
    
    # 创建服务文件
    local service_content="[Unit]
Description=BeeSearch API Service
After=network.target

[Service]
Type=simple
User=$REMOTE_USER
WorkingDirectory=$REMOTE_DIR
Environment=PATH=$REMOTE_DIR/$VENV_DIR/bin
ExecStart=$REMOTE_DIR/$VENV_DIR/bin/python main.py
Restart=always
RestartSec=10
StandardOutput=append:$LOG_DIR/service.log
StandardError=append:$LOG_DIR/error.log
# 端口配置
Environment=PORT=$SERVICE_PORT

[Install]
WantedBy=multi-user.target"
    
    # 写入服务文件
    echo "$service_content" | $ssh_cmd "sudo tee /etc/systemd/system/$SERVICE_NAME.service >/dev/null"
    
    # 重新加载systemd
    $ssh_cmd "sudo systemctl daemon-reload"
    
    print_success "系统服务创建完成"
}

# 启动服务
start_service() {
    print_info "启动服务..."
    
    local ssh_cmd=$(build_ssh_cmd)
    
    # 检查服务是否存在
    if $ssh_cmd "sudo systemctl list-unit-files | grep -q $SERVICE_NAME.service"; then
        # 使用systemd启动
        $ssh_cmd "sudo systemctl start $SERVICE_NAME.service"
        sleep 2
        if $ssh_cmd "sudo systemctl is-active --quiet $SERVICE_NAME.service"; then
            print_success "服务启动成功"
        else
            print_error "服务启动失败"
            $ssh_cmd "sudo systemctl status $SERVICE_NAME.service"
            exit 1
        fi
    else
        # 直接启动
        print_warning "系统服务不存在，尝试直接启动..."
        $ssh_cmd "cd $REMOTE_DIR && source $VENV_DIR/bin/activate && nohup python main.py > $LOG_DIR/service.log 2>&1 &"
        sleep 2
        if $ssh_cmd "pgrep -f 'python.*main.py' >/dev/null"; then
            print_success "服务启动成功（直接启动）"
        else
            print_error "服务启动失败"
            exit 1
        fi
    fi
}

# 停止服务
stop_service() {
    print_info "停止服务..."
    
    local ssh_cmd=$(build_ssh_cmd)
    
    # 检查服务是否存在
    if $ssh_cmd "sudo systemctl list-unit-files | grep -q $SERVICE_NAME.service"; then
        # 使用systemd停止
        $ssh_cmd "sudo systemctl stop $SERVICE_NAME.service"
    fi
    
    # 确保进程已停止
    $ssh_cmd "pkill -f 'python.*main.py' || true"
    
    print_success "服务已停止"
}

# 查看服务状态
show_status() {
    print_info "服务状态:"
    
    local ssh_cmd=$(build_ssh_cmd)
    
    # 检查服务是否存在
    if $ssh_cmd "sudo systemctl list-unit-files | grep -q $SERVICE_NAME.service"; then
        $ssh_cmd "sudo systemctl status $SERVICE_NAME.service --no-pager"
    else
        print_warning "系统服务不存在"
        print_info "检查进程状态:"
        $ssh_cmd "pgrep -f 'python.*main.py' || echo '进程未运行'"
    fi
}

# 查看日志
show_logs() {
    print_info "服务日志:"
    
    local ssh_cmd=$(build_ssh_cmd)
    
    if [[ -f "$LOG_DIR/service.log" ]]; then
        $ssh_cmd "tail -n 50 $LOG_DIR/service.log"
    else
        print_warning "日志文件不存在"
    fi
}

# 备份当前部署
backup_current() {
    print_info "备份当前部署..."
    
    local ssh_cmd=$(build_ssh_cmd)
    
    local backup_name="backup_$(date +%Y%m%d_%H%M%S)"
    $ssh_cmd "
        if [[ -d $REMOTE_DIR/app ]]; then
            cp -r $REMOTE_DIR $BACKUP_DIR/$backup_name
            echo \"备份完成: $BACKUP_DIR/$backup_name\"
        else
            echo \"没有可备份的内容\"
        fi
    "
    
    print_success "备份完成"
}

# 回滚到上一个版本
rollback() {
    print_info "回滚到上一个版本..."
    
    local ssh_cmd=$(build_ssh_cmd)
    
    # 查找最新的备份
    local latest_backup=$($ssh_cmd "ls -t $BACKUP_DIR/ | head -n1")
    
    if [[ -z "$latest_backup" ]]; then
        print_error "没有找到备份"
        exit 1
    fi
    
    print_info "将回滚到: $latest_backup"
    
    # 停止服务
    stop_service
    
    # 恢复备份
    $ssh_cmd "
        rm -rf $REMOTE_DIR
        cp -r $BACKUP_DIR/$latest_backup $REMOTE_DIR
    "
    
    # 启动服务
    start_service
    
    print_success "回滚完成"
}

# 更新配置
update_config() {
    print_info "更新配置文件..."
    
    local ssh_cmd=$(build_ssh_cmd)
    local scp_cmd=$(build_scp_cmd)
    
    # 上传配置文件
    $scp_cmd "$CONFIG_FILE" "$REMOTE_USER@$REMOTE_HOST:$REMOTE_DIR/config.json" >/dev/null
    
    # 重启服务以应用新配置
    restart_service
    
    print_success "配置更新完成"
}

# 重启服务
restart_service() {
    print_info "重启服务..."
    stop_service
    sleep 2
    start_service
}

# 完整部署流程
deploy() {
    print_info "开始完整部署流程..."
    
    check_local_env
    check_remote_env
    upload_files
    install_dependencies
    create_system_service
    start_service
    
    print_success "部署完成！"
    print_info "服务地址: http://$REMOTE_HOST:$SERVICE_PORT"
    print_info "API文档: http://$REMOTE_HOST:$SERVICE_PORT/docs"
    print_info "健康检查: curl http://$REMOTE_HOST:$SERVICE_PORT/health"
}

# 主函数
main() {
    parse_args "$@"
    
    case $COMMAND in
        deploy)
            deploy
            ;;
        upload)
            check_local_env
            check_remote_env
            upload_files
            ;;
        install)
            check_remote_env
            install_dependencies
            ;;
        start)
            check_remote_env
            start_service
            ;;
        stop)
            stop_service
            ;;
        restart)
            check_remote_env
            restart_service
            ;;
        status)
            show_status
            ;;
        logs)
            show_logs
            ;;
        backup)
            check_remote_env
            backup_current
            ;;
        rollback)
            check_remote_env
            rollback
            ;;
        config)
            check_remote_env
            update_config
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