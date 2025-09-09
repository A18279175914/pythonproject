from locust import HttpUser, task, between, events

class MyUser(HttpUser):
    wait_time = between(1, 2)
    host = "http://localhost:8000"  # 设置默认host
    
    @task
    def test_tt(self):
        payload = {"p1": 123}
        with self.client.post("/tt", json=payload, catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"失败: HTTP {response.status_code}")

# 使用装饰器方式添加事件监听
@events.test_start.add_listener
def on_test_start(**kwargs):
    print("压力测试开始")

@events.test_stop.add_listener
def on_test_stop(**kwargs):
    print("压力测试结束")