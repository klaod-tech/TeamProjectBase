# 아키텍처 자동화 예제

`scripts/arch.py`가 제대로 동작하는지 확인하는 작은 예제입니다. PC 4대(인프라, core, run, 운영)를 흉내 냅니다.

```bash
python3 scripts/arch.py questions --root scripts/arch_example
python3 scripts/arch.py render    --root scripts/arch_example
```
결과: `scripts/arch_example/docs/diagrams/architecture.{auto.yaml,d2,mmd}`
