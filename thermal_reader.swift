import Foundation
import IOKit

typealias IOHIDEventSystemClientRef = OpaquePointer

let kIOHIDEventTypeTemperature: Int64 = 15

@_silgen_name("IOHIDEventSystemClientCreate")
func IOHIDEventSystemClientCreate(_ allocator: CFAllocator?) -> Unmanaged<AnyObject>?

@_silgen_name("IOHIDEventSystemClientSetMatching")
func IOHIDEventSystemClientSetMatching(_ client: AnyObject, _ matching: CFDictionary) -> Void

@_silgen_name("IOHIDEventSystemClientCopyServices")
func IOHIDEventSystemClientCopyServices(_ client: AnyObject) -> Unmanaged<CFArray>?

@_silgen_name("IOHIDServiceClientCopyEvent")
func IOHIDServiceClientCopyEvent(_ service: AnyObject, _ type: Int64, _ options: Int32, _ timestamp: Int64) -> Unmanaged<AnyObject>?

@_silgen_name("IOHIDServiceClientCopyProperty")
func IOHIDServiceClientCopyProperty(_ service: AnyObject, _ key: CFString) -> Unmanaged<AnyObject>?

@_silgen_name("IOHIDEventGetFloatValue")
func IOHIDEventGetFloatValue(_ event: AnyObject, _ field: Int64) -> Double

let kIOHIDEventFieldTemperatureLevel: Int64 = (kIOHIDEventTypeTemperature << 16)

guard let clientUnmanaged = IOHIDEventSystemClientCreate(kCFAllocatorDefault) else {
    print("ERROR: no se pudo crear IOHIDEventSystemClient")
    exit(1)
}
let client = clientUnmanaged.takeRetainedValue()

let matching: [String: Any] = [
    "PrimaryUsagePage": 0xff00,
    "PrimaryUsage": 0x0005
]
IOHIDEventSystemClientSetMatching(client, matching as CFDictionary)

guard let servicesUnmanaged = IOHIDEventSystemClientCopyServices(client) else {
    print("ERROR: no se pudieron copiar los servicios HID")
    exit(1)
}
let services = servicesUnmanaged.takeRetainedValue() as NSArray

var found = false

for service in services {
    let serviceObj = service as AnyObject
    guard let nameUnmanaged = IOHIDServiceClientCopyProperty(serviceObj, "Product" as CFString) else {
        continue
    }
    let name = nameUnmanaged.takeRetainedValue() as? String ?? "unknown"

    guard let eventUnmanaged = IOHIDServiceClientCopyEvent(serviceObj, kIOHIDEventTypeTemperature, 0, 0) else {
        continue
    }
    let event = eventUnmanaged.takeRetainedValue()
    let temp = IOHIDEventGetFloatValue(event, kIOHIDEventFieldTemperatureLevel)

    if temp > -50 && temp < 150 {
        print("\(name): \(temp)")
        found = true
    }
}

if !found {
    print("ERROR: no se encontraron sensores de temperatura")
    exit(2)
}
