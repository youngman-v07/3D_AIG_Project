// UV가 없는 모델(골렘, 콜로세움)에 텍스처를 입히기 위해 세 방향에서 투영해 섞는다.
// 골렘은 조각이 회전해도 무늬가 따라가도록 오브젝트 공간, 아레나는 월드 공간을 쓴다.
Shader "BossRaid/TriplanarStone"
{
    Properties
    {
        _AlbedoMap("Albedo", 2D) = "white" {}
        [Normal] _NormalMap("Normal", 2D) = "bump" {}
        _BaseColor("Base Color", Color) = (1, 1, 1, 1)
        // 100%로 덮으면 부자연스러워서, 원래 색 위에 텍스처를 얼마나 진하게 얹을지 정한다. 노멀 세기에도 같이 곱한다.
        _TextureStrength("Texture Strength", Range(0, 1)) = 0.8
        _TileSize("Tile Size (m)", Float) = 4
        _BlendSharpness("Blend Sharpness", Range(1, 16)) = 4
        _NormalStrength("Normal Strength", Range(0, 2)) = 1
        // 넓은 바닥·벽에서 같은 무늬가 반복돼 보이는 것을 큰 범위의 밝기 얼룩으로 가린다.
        _MacroStrength("Macro Variation Strength", Range(0, 1)) = 0.3
        _MacroScale("Macro Scale (m)", Float) = 25
        _Smoothness("Smoothness", Range(0, 1)) = 0.1
        [Toggle(_SPACE_OBJECT)] _ObjectSpace("Object Space (moving parts)", Float) = 0
    }

    SubShader
    {
        Tags
        {
            "RenderType" = "Opaque"
            "RenderPipeline" = "UniversalPipeline"
            "UniversalMaterialType" = "Lit"
            "IgnoreProjector" = "True"
        }
        LOD 300

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        // 모든 패스가 같은 CBUFFER를 써야 SRP Batcher가 동작한다.
        CBUFFER_START(UnityPerMaterial)
            float4 _AlbedoMap_ST;
            float4 _NormalMap_ST;
            half4 _BaseColor;
            half _TextureStrength;
            float _TileSize;
            half _BlendSharpness;
            half _NormalStrength;
            half _MacroStrength;
            float _MacroScale;
            half _Smoothness;
        CBUFFER_END
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }

            ZWrite On
            Cull Back

            HLSLPROGRAM
            #pragma target 2.0
            #pragma vertex TriplanarVertex
            #pragma fragment TriplanarFragment

            #pragma shader_feature_local _SPACE_OBJECT

            // 키워드 목록은 설치된 URP(17.3) Lit.shader의 ForwardLit 패스를 따른다.
            // 이 프로젝트는 라이트맵·화면 공간 그림자를 쓰지 않아 그 키워드는 뺐다.
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _LIGHT_COOKIES
            #pragma multi_compile _ _LIGHT_LAYERS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/RenderingLayers.hlsl"
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Fog.hlsl"
            #pragma multi_compile_instancing
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DOTS.hlsl"

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            TEXTURE2D(_AlbedoMap);  SAMPLER(sampler_AlbedoMap);
            TEXTURE2D(_NormalMap);  SAMPLER(sampler_NormalMap);

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS   : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings
            {
                float4 positionCS  : SV_POSITION;
                float3 positionWS  : TEXCOORD0;
                float3 normalWS    : TEXCOORD1;
                float3 triPosition : TEXCOORD2;  // 투영 좌표(미터 단위)
                float3 triNormal   : TEXCOORD3;  // 투영 방향을 정하는 법선(투영 공간)
                half   fogFactor   : TEXCOORD4;
                UNITY_VERTEX_INPUT_INSTANCE_ID
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings TriplanarVertex(Attributes input)
            {
                Varyings output = (Varyings)0;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, output);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);

                VertexPositionInputs vertexInput = GetVertexPositionInputs(input.positionOS.xyz);
                output.positionCS = vertexInput.positionCS;
                output.positionWS = vertexInput.positionWS;
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                output.fogFactor = ComputeFogFactor(vertexInput.positionCS.z);

            #if defined(_SPACE_OBJECT)
                // 조각마다 스케일이 달라도 Tile Size가 미터 단위로 맞도록 오브젝트 스케일을 곱한다.
                float3 objectScale = float3(
                    length(UNITY_MATRIX_M._m00_m10_m20),
                    length(UNITY_MATRIX_M._m01_m11_m21),
                    length(UNITY_MATRIX_M._m02_m12_m22));
                output.triPosition = input.positionOS.xyz * objectScale;
                output.triNormal = input.normalOS;
            #else
                output.triPosition = vertexInput.positionWS;
                output.triNormal = output.normalWS;
            #endif
                return output;
            }

            half3 TriplanarWeights(float3 normal)
            {
                half3 weights = pow(abs(normal), _BlendSharpness);
                return weights / max(dot(weights, 1.0h), 1e-4h);
            }

            half4 SampleAlbedoTriplanar(float3 position, half3 weights)
            {
                half4 x = SAMPLE_TEXTURE2D(_AlbedoMap, sampler_AlbedoMap, position.zy);
                half4 y = SAMPLE_TEXTURE2D(_AlbedoMap, sampler_AlbedoMap, position.xz);
                half4 z = SAMPLE_TEXTURE2D(_AlbedoMap, sampler_AlbedoMap, position.xy);
                return x * weights.x + y * weights.y + z * weights.z;
            }

            // 축마다 접선 공간 노멀을 그 축 기준으로 돌려 섞는다(whiteout blend).
            half3 SampleNormalTriplanar(float3 position, float3 normal, half3 weights, half strength)
            {
                half3 tnX = UnpackNormalScale(SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, position.zy), strength);
                half3 tnY = UnpackNormalScale(SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, position.xz), strength);
                half3 tnZ = UnpackNormalScale(SAMPLE_TEXTURE2D(_NormalMap, sampler_NormalMap, position.xy), strength);

                half3 axisSign = sign(normal);
                tnX.z *= axisSign.x;
                tnY.z *= axisSign.y;
                tnZ.z *= axisSign.z;

                tnX = half3(tnX.xy + normal.zy, abs(tnX.z) * normal.x);
                tnY = half3(tnY.xy + normal.xz, abs(tnY.z) * normal.y);
                tnZ = half3(tnZ.xy + normal.xy, abs(tnZ.z) * normal.z);

                return normalize(tnX.zyx * weights.x + tnY.xzy * weights.y + tnZ.xyz * weights.z);
            }

            half4 TriplanarFragment(Varyings input) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);

                float3 triNormal = normalize(input.triNormal);
                half3 weights = TriplanarWeights(triNormal);
                float3 tilePosition = input.triPosition / max(_TileSize, 0.01);

                half3 textureColor = SampleAlbedoTriplanar(tilePosition, weights).rgb;
                half3 albedo = lerp(_BaseColor.rgb, _BaseColor.rgb * textureColor, _TextureStrength);

                // 큰 범위 얼룩: 같은 텍스처를 아주 크게 한 번 더 읽어 밝기만 쓴다.
                half macroLuminance = Luminance(SampleAlbedoTriplanar(input.triPosition / max(_MacroScale, 0.01), weights).rgb);
                albedo *= 1.0h + (macroLuminance - 0.5h) * _MacroStrength;

                half3 blendedNormal = SampleNormalTriplanar(tilePosition, triNormal, weights, _NormalStrength * _TextureStrength);
            #if defined(_SPACE_OBJECT)
                half3 normalWS = TransformObjectToWorldNormal(blendedNormal);
            #else
                half3 normalWS = blendedNormal;
            #endif

                InputData inputData = (InputData)0;
                inputData.positionWS = input.positionWS;
                inputData.positionCS = input.positionCS;
                inputData.normalWS = NormalizeNormalPerPixel(normalWS);
                inputData.viewDirectionWS = GetWorldSpaceNormalizeViewDir(input.positionWS);
                inputData.shadowCoord = TransformWorldToShadowCoord(input.positionWS);
                inputData.fogCoord = InitializeInputDataFog(float4(input.positionWS, 1.0), input.fogFactor);
                inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(input.positionCS);
                inputData.bakedGI = SampleSH(inputData.normalWS);
                inputData.shadowMask = half4(1, 1, 1, 1);

                SurfaceData surfaceData = (SurfaceData)0;
                surfaceData.albedo = albedo;
                surfaceData.metallic = 0;
                surfaceData.specular = half3(0, 0, 0);
                surfaceData.smoothness = _Smoothness;
                surfaceData.normalTS = half3(0, 0, 1);
                surfaceData.occlusion = 1;
                surfaceData.alpha = 1;

                half4 color = UniversalFragmentPBR(inputData, surfaceData);
                color.rgb = MixFog(color.rgb, inputData.fogCoord);
                color.a = 1;
                return color;
            }
            ENDHLSL
        }

        // 그림자·깊이 패스는 URP 헬퍼를 그대로 쓴다. _ALPHATEST_ON을 켜지 않으므로 _BaseMap을 참조하지 않는다.
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode" = "ShadowCaster" }

            ZWrite On
            ZTest LEqual
            ColorMask 0
            Cull Back

            HLSLPROGRAM
            #pragma target 2.0
            #pragma vertex ShadowPassVertex
            #pragma fragment ShadowPassFragment
            #pragma multi_compile_instancing
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DOTS.hlsl"
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/Shaders/ShadowCasterPass.hlsl"
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }

            ZWrite On
            ColorMask R
            Cull Back

            HLSLPROGRAM
            #pragma target 2.0
            #pragma vertex DepthOnlyVertex
            #pragma fragment DepthOnlyFragment
            #pragma multi_compile_instancing
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DOTS.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/Shaders/DepthOnlyPass.hlsl"
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals"
            Tags { "LightMode" = "DepthNormals" }

            ZWrite On
            Cull Back

            HLSLPROGRAM
            #pragma target 2.0
            #pragma vertex DepthNormalsVertex
            #pragma fragment DepthNormalsFragment
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/RenderingLayers.hlsl"
            #pragma multi_compile_instancing
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DOTS.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/Shaders/DepthNormalsPass.hlsl"
            ENDHLSL
        }
    }

    FallBack "Hidden/Universal Render Pipeline/FallbackError"
}
