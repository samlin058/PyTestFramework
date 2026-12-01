pipeline {
  agent any

  parameters {
    string(
      name: 'API_BASE_URL',
      // Jenkins 在容器内时，127.0.0.1 指向容器自己；Docker Desktop 用 host.docker.internal 访问宿主机
      defaultValue: 'http://host.docker.internal:8005/',
      description: '被测 API 地址（容器内勿用 127.0.0.1；与 test.yaml 默认端口一致）'
    )
    string(
      name: 'DB_HOST',
      defaultValue: 'host.docker.internal',
      description: 'MySQL 地址（容器内勿用 127.0.0.1）'
    )
    string(name: 'DB_PORT', defaultValue: '3306', description: 'MySQL 端口')
    string(name: 'DB_USER', defaultValue: 'root', description: 'MySQL 用户')
    password(name: 'DB_PASSWORD', defaultValue: '123456', description: 'MySQL 密码')
    string(name: 'DB_NAME', defaultValue: 'aitf', description: 'MySQL 库名')
  }

  environment {
    ENV = 'test'
    PYTHONUNBUFFERED = '1'
    API_BASE_URL = "${params.API_BASE_URL}"
    DB_HOST = "${params.DB_HOST}"
    DB_PORT = "${params.DB_PORT}"
    DB_USER = "${params.DB_USER}"
    DB_PASSWORD = "${params.DB_PASSWORD}"
    DB_NAME = "${params.DB_NAME}"
  }

  stages {
    stage('Setup') {
      steps {
        sh '''
          python -m venv .venv || true
          . .venv/bin/activate
          pip install -U pip
          pip install -r requirements.txt
        '''
      }
    }

    stage('Test') {
      steps {
        sh '''
          . .venv/bin/activate
          echo "API_BASE_URL=${API_BASE_URL}"
          echo "DB_HOST=${DB_HOST} DB_PORT=${DB_PORT} DB_NAME=${DB_NAME}"
          mkdir -p reports/allure-results
          pytest -m api --alluredir=reports/allure-results --clean-alluredir
        '''
      }
    }

    stage('Allure Report') {
      steps {
        sh '''
          if command -v allure >/dev/null 2>&1; then
            allure generate reports/allure-results -o reports/allure-report --clean
          else
            echo "allure CLI not found; raw results kept in reports/allure-results"
          fi
        '''
        allure includeProperties: false, jdk: '', results: [[path: 'reports/allure-results']]
      }
    }

    stage('Notify') {
      steps {
        echo 'Detailed results are sent by pytest_terminal_summary when NOTIFY_WEBHOOK is set.'
        sh '''
          . .venv/bin/activate
          # Pipeline-level fallback (useful if Test stage aborted before pytest summary).
          if [ -n "${NOTIFY_WEBHOOK:-}" ] && [ "${NOTIFY_PIPELINE:-0}" = "1" ]; then
            python -c "from service.report_ci.notify import notify_from_env; notify_from_env('PyTestFramework', 'Jenkins pipeline finished: ${BUILD_URL:-}')"
          fi
        '''
      }
    }
  }

  post {
    always {
      archiveArtifacts artifacts: 'reports/**/*', allowEmptyArchive: true
    }
  }
}

