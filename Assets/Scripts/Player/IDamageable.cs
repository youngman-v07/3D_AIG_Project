using UnityEngine;

/// <summary>
/// 공격을 받을 수 있는 대상(보스)이 구현하는 인터페이스. (개발자 B가 보스에 구현)
/// hitPoint 가 보스 가슴의 핵(약점) 근처인지 판단해 추가 피해를 주는 것은 보스 쪽에서 처리한다.
/// </summary>
public interface IDamageable
{
    /// <param name="amount">기본 피해량</param>
    /// <param name="hitPoint">타격 지점(월드 좌표)</param>
    /// <param name="isHeavy">강공격 여부</param>
    void TakeDamage(float amount, Vector3 hitPoint, bool isHeavy);
}
