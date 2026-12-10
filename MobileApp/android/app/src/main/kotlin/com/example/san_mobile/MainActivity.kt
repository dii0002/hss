package com.example.san_mobile

import android.content.Context
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "san.atelier/settings")
            .setMethodCallHandler { call, result ->
                val preferences = getSharedPreferences("san_atelier", Context.MODE_PRIVATE)
                when (call.method) {
                    "getApiBaseUrl" -> result.success(preferences.getString("api_base_url", null))
                    "setApiBaseUrl" -> {
                        val value = call.argument<String>("value")
                        if (value.isNullOrBlank()) {
                            result.error("invalid_value", "Server address is empty", null)
                        } else {
                            preferences.edit().putString("api_base_url", value).apply()
                            result.success(true)
                        }
                    }
                    else -> result.notImplemented()
                }
            }
    }
}
